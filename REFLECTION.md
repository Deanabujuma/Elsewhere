# Reflection — Elsewhere

## What You Misjudged

Reread your approved proposal. Identify one thing you misjudged about your project, such as the scope, a business rule, or a technology choice. Quote the original text from your proposal. Explain what the final application shows instead and when you recognized the need for a change.

In my original proposal, I underestimated the importance of visual appeal and user interaction. My original proposal stated, "For the first version, I will focus on destination discovery, personal bucket lists, and basic travel itineraries." During the initial stages of development, I realized that the application was not as visually appealing or interactive as I had originally envisioned. I wanted to build upon my previous API project by incorporating more personalized features. I wanted users to be able to create their own trips, save destinations, and leave commentary based on their personal travel experiences. I recognized the need for a change during manual verification of the initial design. Although the application was functional, it did not provide the experience I wanted users to have. The final application became more interactive and catered more effectively to individuals who enjoy traveling, discovering new destinations, and planning their experiences.

## When You Overrode the Agent

Describe a moment when you rejected or changed the agent's output or recommendation. Cite the PROMPTS.md entry or commit where it happened. Explain how you recognized that the output was wrong or did not fit your project, and what you did instead.

One of the most significant instances in which I overrode the agent was during the design process. Although the initial application met the functional requirements, I felt that its appearance was outdated and did not accurately represent my vision for Elsewhere. Rather than accepting the original design, I requested multiple interactive prototypes that allowed me to compare different layouts, color schemes, and interactive components. I ultimately selected a cinematic dark design that I felt was more modern and appropriate for a travel discovery platform. I also requested changes to the destination cards, review section, and dropdown menus without compromising their existing functionality. A specific example is documented in PROMPTS.md, Prompt 77, where I redirected the agent to replace the native dropdown menus while preserving the existing search bar, filtering functionality, and accessibility. This experience demonstrated the importance of evaluating the agent's output rather than accepting an implementation simply because it functions correctly.


## Your Least Confident Area

Name the part of your application you are least confident about. This could be some code that you can't explain, a feature that you think doesn't work properly, or an area of your application, if given more time, you feel needs more improvement. Describe the specifics and explain the next steps you would take.


My least confident area was the external API integration, specifically the staff-only destination import functionality. I initially had difficulty finding an API that provided the necessary destination information for my application. Although I ultimately selected OpenTripMap, integrating the API required additional consideration regarding data retrieval, error handling, user permissions, and the accuracy of imported information. I also found certain aspects of authentication, registration, and authorization challenging, particularly distinguishing the permissions of regular users from those of staff members. If given additional time, I would focus on strengthening my understanding of API documentation, authentication, and error handling. I would also conduct additional manual verification of unsuccessful API requests, including invalid credentials, to better understand how the application responds to failures.

## Then and Now

Compare your work on an early assignment with your final project work. Describe one thing you did differently in this project because of what happened in an earlier project. Point to specifics.

Compared to my previous API project, my development process has become more intentional and focused on the overall user experience. In my previous project, I was primarily focused on meeting the technical requirements and ensuring that the application functioned correctly. With Elsewhere, I wanted to develop an application that was not only functional but also visually appealing, interactive, and easy for users to navigate. I placed greater emphasis on evaluating the application through manual verification and using those observations to guide subsequent development decisions. For example, I compared multiple interactive prototypes before implementing the final design rather than immediately accepting the agent's initial recommendation. I also became more conscious of maintainability and how the application could be modified or expanded in the future. Rather than developing something solely to fulfill the requirements of an assignment, I wanted to create an application that I could continue developing beyond this course.