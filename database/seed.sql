USE dummy_synapse;

-- =========================================
-- SYNTHETIC EMPLOYEES
-- =========================================

INSERT INTO employee
(name, email, phone, github_url, linkedin_url, role, joined_date, experience_years)
VALUES
('Rahul Sharma', 'rahul.sharma@example.com', '+91-9000000001',
 'https://github.com/rahulsharma',
 'https://linkedin.com/in/rahulsharma',
 'Backend Engineer', '2022-06-15', 4.0),

('Priya Reddy', 'priya.reddy@example.com', '+91-9000000002',
 'https://github.com/priyareddy',
 'https://linkedin.com/in/priyareddy',
 'Machine Learning Engineer', '2021-08-10', 5.0),

('Arjun Kumar', 'arjun.kumar@example.com', '+91-9000000003',
 'https://github.com/arjunkumar',
 'https://linkedin.com/in/arjunkumar',
 'Frontend Engineer', '2023-01-12', 3.0),

('Sneha Rao', 'sneha.rao@example.com', '+91-9000000004',
 'https://github.com/sneharao',
 'https://linkedin.com/in/sneharao',
 'Data Engineer', '2022-03-20', 4.0),

('Vikram Singh', 'vikram.singh@example.com', '+91-9000000005',
 'https://github.com/vikramsingh',
 'https://linkedin.com/in/vikramsingh',
 'DevOps Engineer', '2020-11-05', 6.0),

('Ananya Patel', 'ananya.patel@example.com', '+91-9000000006',
 'https://github.com/ananyapatel',
 'https://linkedin.com/in/ananyapatel',
 'AI Engineer', '2022-07-18', 4.0),

('Karthik Rao', 'karthik.rao@example.com', '+91-9000000007',
 'https://github.com/karthikrao',
 'https://linkedin.com/in/karthikrao',
 'Software Engineer', '2023-05-22', 3.0),

('Meera Nair', 'meera.nair@example.com', '+91-9000000008',
 'https://github.com/meeranair',
 'https://linkedin.com/in/meeranair',
 'Cloud Engineer', '2021-02-14', 5.0),

('Aditya Verma', 'aditya.verma@example.com', '+91-9000000009',
 'https://github.com/adityaverma',
 'https://linkedin.com/in/adityaverma',
 'Security Engineer', '2022-09-01', 4.0),

('Ishita Gupta', 'ishita.gupta@example.com', '+91-9000000010',
 'https://github.com/ishitagupta',
 'https://linkedin.com/in/ishitagupta',
 'Software Engineer', '2023-07-10', 3.0);


-- =========================================
-- TECHNOLOGIES
-- =========================================

INSERT INTO technology
(technology_name, category)
VALUES
('Python', 'Language'),
('Java', 'Language'),
('JavaScript', 'Language'),
('FastAPI', 'Framework'),
('Spring Boot', 'Framework'),
('React', 'Framework'),
('Django', 'Framework'),
('PostgreSQL', 'Database'),
('MySQL', 'Database'),
('MongoDB', 'Database'),
('Redis', 'Database'),
('Docker', 'DevOps'),
('Kubernetes', 'DevOps'),
('AWS', 'Cloud'),
('Machine Learning', 'AI'),
('Deep Learning', 'AI'),
('RAG', 'AI'),
('LangChain', 'AI'),
('LangGraph', 'AI');