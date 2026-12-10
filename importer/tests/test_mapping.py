"""Category ↔ kinds mapping and field mapping (D7 #10–12)."""

from decimal import Decimal

from django.test import SimpleTestCase

from importer.services import mapping

from .fixtures import DETAIL_FULL, DETAIL_MINIMAL


class KindsTests(SimpleTestCase):
    def test_category_to_kinds(self):
        expected = {
            "national_park": "national_parks",
            "beach": "beaches",
            "waterfall": "waterfalls",
            "hot_spring": "hot_springs,geysers",
            "mountain": "mountain_peaks,volcanoes",
            "lake": "crater_lakes,rift_lakes,salt_lakes,other_lakes,lagoons",
            "cave": "caves",
            "landmark": "monuments_and_memorials,historic_architecture,towers,bridges,lighthouses",
            "": "natural,architecture,historic",
        }
        for category, kinds in expected.items():
            self.assertEqual(mapping.kinds_for_category(category), kinds, category)

    def test_precedence(self):
        cases = {
            "waterfalls,natural_springs,hot_springs": "hot_spring",
            "natural,beaches,golden_sand_beaches": "beach",
            "natural,black_sand_beaches": "beach",
            "caves,waterfalls": "waterfall",
            "volcanoes,national_parks": "mountain",
            "natural,national_parks": "national_park",
            "towers,historic": "landmark",
            "rift_lakes": "lake",
            "museums": "other",
            "": "other",
            None: "other",
        }
        for kinds, category in cases.items():
            self.assertEqual(mapping.category_for_kinds(kinds), category, kinds)


class FieldMappingTests(SimpleTestCase):
    def test_full_detail(self):
        f = mapping.destination_fields_from_detail(DETAIL_FULL, "IS")
        self.assertEqual(f["otm_xid"], "N123")
        self.assertEqual(f["name"], "Elliðaárfoss")
        self.assertEqual(f["category"], "waterfall")
        self.assertEqual(f["country"], "IS")
        self.assertEqual(f["region"], "")
        self.assertEqual(f["latitude"], Decimal("64.119877"))
        self.assertEqual(f["longitude"], Decimal("-21.841235"))
        self.assertEqual(f["description"], "A river with small falls in the city.")
        self.assertEqual(f["image_url"], "https://upload.wikimedia.org/x/falls.jpg")
        self.assertIn("OpenTripMap", f["image_credit"])  # pre-filled; admin verifies (D12)
        self.assertEqual(f["external_url"], DETAIL_FULL["wikipedia"])

    def test_minimal_detail(self):
        f = mapping.destination_fields_from_detail(DETAIL_MINIMAL, "IS")
        self.assertEqual(f["description"], "")
        self.assertEqual(f["image_url"], "")
        self.assertEqual(f["image_credit"], "")
        self.assertEqual(f["external_url"], "")
        self.assertEqual(f["category"], "hot_spring")

    def test_description_fallback_to_info(self):
        detail = dict(DETAIL_MINIMAL, info={"descr": "  From info.  "})
        self.assertEqual(
            mapping.destination_fields_from_detail(detail, "IS")["description"], "From info."
        )

    def test_non_http_image_and_links_dropped(self):
        detail = dict(
            DETAIL_MINIMAL,
            preview={"source": "javascript:alert(1)"},
            wikipedia="ftp://x",
            url="notaurl",
            otm="https://opentripmap.com/en/card/W456",
        )
        f = mapping.destination_fields_from_detail(detail, "IS")
        self.assertEqual(f["image_url"], "")
        self.assertEqual(f["external_url"], "https://opentripmap.com/en/card/W456")

    def test_rejections(self):
        bad = [
            dict(DETAIL_MINIMAL, name="   "),
            {k: v for k, v in DETAIL_MINIMAL.items() if k != "name"},
            dict(DETAIL_MINIMAL, xid=""),
            dict(DETAIL_MINIMAL, point={"lat": "x", "lon": 1}),
            dict(DETAIL_MINIMAL, point={"lat": 91, "lon": 1}),
            dict(DETAIL_MINIMAL, point={"lat": 1, "lon": -181}),
            {k: v for k, v in DETAIL_MINIMAL.items() if k != "point"},
            ["not", "an", "object"],
        ]
        for detail in bad:
            with self.assertRaises(mapping.ImportRejected):
                mapping.destination_fields_from_detail(detail, "IS")
