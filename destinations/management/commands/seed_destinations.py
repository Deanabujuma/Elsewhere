"""Load curated destinations from destinations/seed/destinations.json (D14).

Default: create missing records only; existing ones (admin edits, imports) are left alone.
--update: also refresh existing *seed* records from the file (never imports, never is_published).
The whole file is validated first; any invalid record aborts the run with nothing written.
"""

import json
from pathlib import Path

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from destinations.models import Destination

DEFAULT_FILE = Path(settings.BASE_DIR) / "destinations" / "seed" / "destinations.json"
REQUIRED = ["slug", "name", "category", "country", "description", "latitude", "longitude"]
OPTIONAL = ["region", "climate", "image_url", "image_credit", "external_url"]
FIELDS = REQUIRED[1:] + OPTIONAL  # everything except the identity key


class Command(BaseCommand):
    help = "Create curated seed destinations (use --update to refresh existing seed records)."

    def add_arguments(self, parser):
        parser.add_argument("--file", default=str(DEFAULT_FILE), help="Path to the seed JSON file.")
        parser.add_argument(
            "--update",
            action="store_true",
            help="Also update existing seed records (OpenTripMap imports are never changed).",
        )

    def handle(self, *args, **options):
        records = self._load(Path(options["file"]))
        self._validate(records)
        created = updated = unchanged = skipped = 0

        with transaction.atomic():
            # Created in reverse so the file's first record is the newest (top of the feed, D18).
            for data in reversed(records):
                existing = Destination.objects.filter(slug=data["slug"]).first()
                if existing is None:
                    self._candidate(data).save()  # already validated above
                    created += 1
                elif not options["update"]:
                    unchanged += 1
                elif existing.source != Destination.Source.SEED:
                    skipped += 1
                    self.stderr.write(
                        self.style.WARNING(
                            f"Skipped '{existing.slug}': not seed-managed ({existing.source})."
                        )
                    )
                else:
                    changed = False
                    candidate = self._candidate(data)
                    for field in FIELDS:
                        new = getattr(candidate, field)
                        # Compare values, not text: Decimal("37.3") == Decimal("37.300000").
                        if getattr(existing, field) != new:
                            setattr(existing, field, new)
                            changed = True
                    if changed:
                        existing.full_clean()
                        existing.save()
                        updated += 1
                    else:
                        unchanged += 1

        summary = f"Created {created}, Updated {updated}, Unchanged {unchanged}"
        if skipped:
            summary += f", Skipped {skipped} (not seed-managed)"
        self.stdout.write(self.style.SUCCESS(summary))

    def _load(self, path):
        try:
            records = json.loads(path.read_text(encoding="utf-8"))
        except FileNotFoundError as exc:
            raise CommandError(f"Seed file not found: {path}") from exc
        except json.JSONDecodeError as exc:
            raise CommandError(f"Seed file is not valid JSON: {exc}") from exc
        if not isinstance(records, list) or not all(isinstance(r, dict) for r in records):
            raise CommandError("Seed file must contain a JSON list of objects.")
        return records

    def _candidate(self, data):
        """An unsaved Destination built from a record, normalised the same way the model does."""
        d = Destination(
            slug=data.get("slug", ""),
            source=Destination.Source.SEED,
            is_published=True,
            **{f: data.get(f, "") for f in FIELDS},
        )
        d.description = (d.description or "").strip()
        # Round-trip decimals through the field so comparisons with stored values match.
        for field in ("latitude", "longitude"):
            # str() first: JSON floats like 63.4035 must not become long binary fractions.
            value = getattr(d, field)
            value = str(value) if isinstance(value, float) else value
            setattr(d, field, Destination._meta.get_field(field).to_python(value))
        return d

    def _validate(self, records):
        errors, seen = [], set()
        for index, data in enumerate(records):
            label = f"record {index} ('{data.get('slug', '?')}')"
            missing = [k for k in REQUIRED if k not in data]
            if missing:
                errors.append(f"{label}: missing {', '.join(missing)}")
                continue
            if data["slug"] in seen:
                errors.append(f"{label}: duplicate slug in file")
            seen.add(data["slug"])
            try:
                # Uniqueness is handled by the create/update logic, not the validator.
                self._candidate(data).full_clean(validate_unique=False, validate_constraints=False)
            except ValidationError as exc:
                problems = "; ".join(f"{k}: {' '.join(v)}" for k, v in exc.message_dict.items())
                errors.append(f"{label}: {problems}")
            except (TypeError, ValueError) as exc:
                errors.append(f"{label}: {exc}")
        if errors:
            raise CommandError("Seed file has problems; nothing was written.\n" + "\n".join(errors))
