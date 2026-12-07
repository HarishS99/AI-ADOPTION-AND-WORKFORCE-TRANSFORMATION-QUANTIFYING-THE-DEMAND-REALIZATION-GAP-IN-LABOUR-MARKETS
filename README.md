**AI Adoption and Workforce Transformation**
**Quantifying the Demand–Realization Gap in Labour Markets**

**An Academic Capstone Project for IIM Ahmedabad's ePGD- Advanced Business Analytics 2025-26**

**👥 Project Team - Students of IIM Ahmedabad**

1. Hari Narayanan Lakshmi Narayanan
2. Harish Subramanian
3. Shambhavi Dubey
4. Shubham Darak
5. Soumendu Guin

**Faculty Guide: Prof. Sundaravalli Narayanaswami, Public Systems Group, Department of Operations and Decision Sciences**


**📌 Project Overview**

This project investigates how Generative Artificial Intelligence (AI) is transforming labour markets, focusing on the gap between employer demand for AI-related skills and the actual effects on employment and wages.

Using publicly available datasets from the United States and India, the study examines whether the widespread adoption of AI following the launch of ChatGPT in November 2022 has resulted in measurable changes in labour-market outcomes.

The central theme of the research is the Demand–Realization Gap:
**Demand Side**: How quickly employers are increasing their demand for AI-related skills.
**Realization Side**: How AI exposure translates into actual changes in employment, wages, and working hours.

The study combines econometric analysis, labour-market statistics, occupational AI-exposure measures, and job-description text analysis to develop an evidence-based understanding of AI's impact on the workforce.

**🎯 Research Objectives**
1. Measure the change in employer demand for AI-related skills following ChatGPT's introduction.
2. Investigate the relationship between occupational AI exposure and employment and wage outcomes.
3. Examine differences in AI exposure between Indian and US labour markets.
4. Analyse how AI-related skills have evolved in Indian job postings.
5. Identify differences in the effects of AI across entry-level, prime-age, and older workers.
6. Distinguish causally identified findings from descriptive evidence.

**📊 Datasets Used**
The project uses genuine, publicly available datasets from multiple sources.
Dataset | Source |  Purpose
---| --- | --- 
Occupational Employment and Wage Statistics (OEWS) |  US Bureau of Labor Statistics |  Employment and wage analysis
Current Population Survey (CPS-MORG) |  National Bureau of Economic Research |  Worker-level wage analysis
Occupational AI Exposure Scores |  Eloundou et al. (2024) |  Measuring occupational AI exposure
ILOSTAT |  International Labour Organization |  India's occupational employment structure
AI Job Posting Shares |  Lightcast / Stanford AI Index |  Cross-country AI hiring demand
Naukri Jobs 2016 |  PromptCloud |  Historical AI/ML skill demand
Naukri Jobs 2024 |  Akkurt |  Generative AI skill demand
data_jobs (2023) |  Luke Barousse |  India–US machine learning hiring comparison
Teleworkability Data |  Dingel & Neiman (2020) |  Controlling for remote-work exposure

**Important Data Sources**
1. BLS: https://www.bls.gov/oes/
2. NBER CPS: https://data.nber.org/morg/annual/
3. OpenAI Occupational Exposure Dataset: https://github.com/openai/GPTs-are-GPTs
4. ILOSTAT: https://ilostat.ilo.org/
5. Our World in Data: https://ourworldindata.org/grapher/share-artificial-intelligence-job-postings
6. Naukri Jobs Dataset: https://www.kaggle.com/datasets/promptcloud/jobs-on-naukricom
7. Naukri 2024 Dataset: https://huggingface.co/datasets/muhammetakkurt/naukri-jobs-dataset
8. data_jobs: https://huggingface.co/datasets/lukebarousse/data_jobs

   
**⚙️ Methodology**

The research employs a combination of econometric and descriptive analytical techniques.

**1. Difference-in-Differences (DiD)**
Used to estimate the relationship between occupational AI exposure and changes in labour-market outcomes before and after ChatGPT's introduction.

**2. Event Study Analysis**
Examines how the impact of AI exposure evolves over time, with 2022 serving as the reference year.

**3. Fixed Effects Regression**
Occupation and year fixed effects are incorporated to account for occupation-specific characteristics and common time-related changes.

**4. Robustness and Placebo Testing**
The research examines:
  a. Parallel trends assumptions.
  b. Pre-existing occupational trends.
  c. COVID-19 and remote-work confounding effects.
  d. Placebo intervention tests.
  5. Worker-Level Wage Analysis
Uses representative CPS microdata to investigate wage effects across different age groups.

**6. India Workforce Exposure Analysis**
Uses a shift-share approach to map US occupational AI-exposure scores onto India's occupational employment structure using ISCO-08 classifications.

**7. Job Description Text Analysis**
Uses keyword-based text analysis to identify traditional AI/ML and emerging Generative AI skills in Indian job advertisements.

**🔍 Key Findings**

**1. AI Hiring Demand Increased Significantly**
The cross-country event study identified a substantial increase in the share of AI-related job postings following ChatGPT.
  2023: -9.4% relative to 2022.
  2024: +15.4% relative to 2022.
  2025: +76.0% relative to 2022.
The acceleration passed the placebo test, supporting the presence of a genuine post-ChatGPT demand shift.

**2. Wage Benefits Differ Across Age Groups**
The analysis of 334,392 CPS workers identified heterogeneous wage effects.

Worker Group |  Wage Effect per SD of AI Exposure
--- | ---
Entry-level (22–30) |  -0.2%
Prime-age (31–50) |  +1.7%
Older (51–65) |  +1.0%
All workers |  +1.1%

The results suggest that experienced workers are currently better positioned to realise wage benefits from AI exposure, while comparable benefits are not yet evident for entry-level workers.

**3. India's Workforce Has Lower Aggregate AI Exposure**

The occupational exposure read-across identified:
  1. India aggregate AI exposure: 0.178.
  2. US aggregate AI exposure: 0.315.
  3. Employment in above-average-exposure occupations: 13.6% in India versus 56.5% in the US.
India's AI exposure is concentrated in a relatively small white-collar workforce segment, including IT/ITES, professional, clerical, and managerial occupations.

**5. Generative AI Skills Are Emerging in Indian Job Postings**

Analysis of Naukri job descriptions revealed:
  1. AI/ML skill demand in comparable technology roles increased from 2.8% in 2016 to 10.3% in 2024.
  2. Generative AI terminology emerged from near-zero levels.
  3. Frequently observed terms included Generative AI, Large Language Models, Transformers, and Prompt Engineering.\
     
**6. No Robust Aggregate Employment Displacement Yet**
The occupation-level analysis did not identify a statistically robust post-ChatGPT employment displacement effect through 2024.

**The overall findings indicate that employer demand is changing faster than realised employment outcomes.**

**💡 Business and Policy Implications**
The findings highlight several implications:
1. **Workforce Reskilling**: Invest in AI-related skills, particularly for early-career professionals.
2. **Education**: Integrate human–AI collaboration into academic and professional curricula.
3. **Corporate Strategy**: Treat AI as a productivity-enhancement opportunity while evaluating workforce restructuring carefully.
4. **Talent Management**: Reconsider entry-level roles and training pipelines as AI absorbs routine tasks.
5. **Policy Development**: Prioritise reskilling in India's strategically important AI-exposed occupational segments.

   
**⚠️ Limitations**
  1. US OEWS data is not specifically designed for year-to-year employment comparisons.
  2. Indian job-posting datasets are available as two non-continuous snapshots.
  3. India's occupational exposure analysis is descriptive and relies on transferring US task-exposure scores.
  4. A representative Indian occupation-level wage panel was not available for this analysis.
  5. The post-ChatGPT observation window is relatively short.
   
**Future research could incorporate additional 2025–26 data and Indian Periodic Labour Force Survey (PLFS) microdata.**

**📚 Academic References**
Key research informing the project includes:
  1. **Eloundou et al. (2024)** – GPTs are GPTs: An Early Look at the Labor Market Impact Potential of Large Language Models.
  2. **Autor, Levy & Murnane (2003)** – The Skill Content of Recent Technological Change.
  3.**Acemoglu & Restrepo (2019)** – Automation and New Tasks: How Technology Displaces and Reinstates Labor.
  4. **Brynjolfsson, Li & Raymond (2023)** – Generative AI at Work.
  5. **Dingel & Neiman (2020)** – How Many Jobs Can Be Done at Home?

**🎓 Project Information**
Attribute |  Details
--- |---
Project Type |  Academic Capstone Project
Domain |  Advanced Business Analytics
Research Area |  Artificial Intelligence and Labour Economics
Geographic Focus |  India and United States
Study Period |  2016–2025
Primary Methodology |  Difference-in-Differences and Event Study
Institution |  Indian Institute of Management Ahmedabad

**Core Research Insight:**
AI's impact on labour markets is appearing first in what employers demand, while its effects on actual wages and employment are emerging more gradually. Understanding this gap is essential for preparing workers, organisations, and policymakers for an AI-driven economy.
