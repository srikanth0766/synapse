"""
this is the file for ocr extraction from resume
workflow:-
some dude in the office uploads the resume in the front end(dont worry about it yet)
so when the resume is uploaded, the resume should be saved in data/resumes
what should be extracted from the resume:-
Extract:summary, primary_domains, specializations
These are useful signals for expert matching.

also look for sections like technical skills or skills and if there are any wors in that
its worth extracting. Don't just save the entire skills string.
Extract individual technologies and categorize them

for example:-
Python        → Language
Java          → Language
FastAPI       → Framework
Django        → Framework
React.js      → Framework
PostgreSQL    → Database
MySQL         → Database
Redis         → Database/Cache
AWS           → Cloud
Docker        → DevOps
Kubernetes    → DevOps
Machine Learning → AI
Generative AI → AI
RAG           → AI
Jira          → Tool
REST APIs     → Concept

something like this(remember this is just an example)
this should be able to populate 
Employee
    ↓
Employee_Technology
    ↓
Technology

if there is any expereince found we need to extract things like this
company
role
start_date
end_date
responsibilities
technologies_used
domain
achievements
metrics

if there are projects found extracting 
project_name
date
technologies
description
responsibilities
domain
problems_solved
achievements
metrics
stuff like this is also important

so you get an idea about what to extract right, based on this you think and take descision
autonomously and neatly write the code(i might be giving too many fields for extraction
maybe they are not necessary but you look properly and write code ill see what ill have to do)
"""