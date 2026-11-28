import sqlite3
import pandas as pd
from collections import Counter, defaultdict

conn = sqlite3.connect('data/processed/bhu_analytics.db')

print("Testing Subject Area and Research Domain Classification across 48,676 records...")

df = pd.read_sql_query("""
    SELECT Original_Record_ID, Title, [Source title] as Journal, 
           Mapped_Departments, Mapped_Institutes, 
           [Author Keywords], [Index Keywords], Publication_Year, Cited_By_Num
    FROM master_publications
""", conn)

# Define Department -> Subject Areas mapping
DEPT_TO_SUBJECTS = {
    'Department of Physics': ['Physics and Astronomy', 'Materials Science'],
    'Department of Chemistry': ['Chemistry', 'Chemical Engineering'],
    'Department of Mathematics': ['Mathematics'],
    'Department of Statistics': ['Mathematics', 'Decision Sciences'],
    'Department of Computer Science': ['Computer Science'],
    'Department of Botany': ['Agricultural and Biological Sciences', 'Biochemistry, Genetics and Molecular Biology'],
    'Department of Zoology': ['Agricultural and Biological Sciences', 'Biochemistry, Genetics and Molecular Biology'],
    'Department of Geology': ['Earth and Planetary Sciences', 'Environmental Science'],
    'Department of Geophysics': ['Earth and Planetary Sciences', 'Physics and Astronomy'],
    'Department of Geography': ['Social Sciences', 'Earth and Planetary Sciences'],
    'Department of Biochemistry': ['Biochemistry, Genetics and Molecular Biology', 'Medicine'],
    'Department of Molecular and Human Genetics': ['Biochemistry, Genetics and Molecular Biology', 'Medicine'],
    'Department of Biotechnology': ['Biochemistry, Genetics and Molecular Biology', 'Chemical Engineering'],
    'Institute of Science (General)': ['Physics and Astronomy', 'Chemistry', 'Agricultural and Biological Sciences'],
    
    # Medical Sciences
    'Department of Medicine': ['Medicine'],
    'Department of Surgery': ['Medicine'],
    'Department of Pediatrics': ['Medicine'],
    'Department of Pharmacology': ['Pharmacology, Toxicology and Pharmaceutics', 'Medicine'],
    'Department of Pathology': ['Medicine', 'Biochemistry, Genetics and Molecular Biology'],
    'Department of Microbiology': ['Immunology and Microbiology', 'Medicine'],
    'Department of Cardiology': ['Medicine'],
    'Department of Neurology': ['Neuroscience', 'Medicine'],
    'Department of Neurosurgery': ['Neuroscience', 'Medicine'],
    'Department of Radiodiagnosis': ['Medicine'],
    'Department of Radiotherapy and Radiation Medicine': ['Medicine'],
    'Department of Psychiatry': ['Psychology', 'Medicine'],
    'Department of Obstetrics and Gynaecology': ['Medicine'],
    'Department of Orthopaedics': ['Medicine'],
    'Department of Ophthalmology': ['Medicine'],
    'Department of ENT': ['Medicine'],
    'Department of Dermatology and Venereology': ['Medicine'],
    'Department of Anatomy': ['Medicine', 'Biochemistry, Genetics and Molecular Biology'],
    'Department of Physiology': ['Medicine', 'Neuroscience'],
    'Department of Forensic Medicine': ['Medicine'],
    'Department of Nephrology': ['Medicine'],
    'Department of Gastroenterology': ['Medicine'],
    'Department of Endocrinology and Metabolism': ['Medicine'],
    'Department of Surgical Oncology': ['Medicine'],
    'Department of Community Medicine': ['Medicine', 'Health Professions'],
    'Department of Anesthesiology': ['Medicine'],
    'Department of Dentistry': ['Dentistry'],
    'College of Nursing': ['Nursing'],
    'Institute of Medical Sciences (General)': ['Medicine', 'Immunology and Microbiology'],
    
    # Ayurveda
    'Department of Dravyaguna': ['Pharmacology, Toxicology and Pharmaceutics', 'Medicine'],
    'Department of Rasa Shastra and Bhaishajya Kalpana': ['Pharmacology, Toxicology and Pharmaceutics', 'Chemistry'],
    'Department of Kayachikitsa': ['Medicine'],
    'Department of Shalya Tantra': ['Medicine'],
    'Department of Kriya Sharir': ['Medicine', 'Agricultural and Biological Sciences'],
    'Department of Rachana Sharir': ['Medicine'],
    'Department of Prasuti Tantra': ['Medicine'],
    'Department of Kaumarbhritya': ['Medicine'],
    'Department of Shalakya Tantra': ['Medicine'],
    'Department of Siddhanta Darshan': ['Arts and Humanities', 'Medicine'],
    'Department of Swasthavritta and Yoga': ['Health Professions', 'Medicine'],
    'Faculty of Ayurveda (General)': ['Medicine', 'Pharmacology, Toxicology and Pharmaceutics'],
    
    # Agricultural Sciences
    'Department of Agronomy': ['Agricultural and Biological Sciences'],
    'Department of Genetics and Plant Breeding': ['Agricultural and Biological Sciences', 'Biochemistry, Genetics and Molecular Biology'],
    'Department of Soil Science and Agricultural Chemistry': ['Agricultural and Biological Sciences', 'Environmental Science'],
    'Department of Horticulture': ['Agricultural and Biological Sciences'],
    'Department of Plant Pathology': ['Agricultural and Biological Sciences', 'Immunology and Microbiology'],
    'Department of Entomology and Agricultural Zoology': ['Agricultural and Biological Sciences'],
    'Department of Agricultural Economics': ['Economics, Econometrics and Finance', 'Agricultural and Biological Sciences'],
    'Department of Agricultural Engineering': ['Engineering', 'Agricultural and Biological Sciences'],
    'Department of Extension Education': ['Social Sciences', 'Agricultural and Biological Sciences'],
    'Department of Animal Husbandry and Dairying': ['Veterinary', 'Agricultural and Biological Sciences'],
    'Department of Plant Physiology': ['Agricultural and Biological Sciences', 'Biochemistry, Genetics and Molecular Biology'],
    'Institute of Agricultural Sciences (General)': ['Agricultural and Biological Sciences'],
    
    # Environment
    'Institute of Environment and Sustainable Development': ['Environmental Science', 'Earth and Planetary Sciences'],
    
    # Arts and Humanities
    'Department of History': ['Arts and Humanities'],
    'Department of Philosophy and Religion': ['Arts and Humanities'],
    'Department of Sanskrit': ['Arts and Humanities'],
    'Department of English': ['Arts and Humanities'],
    'Department of Hindi': ['Arts and Humanities'],
    'Department of Ancient Indian History, Culture and Archaeology (AIHC)': ['Arts and Humanities', 'Social Sciences'],
    'Department of Linguistics': ['Arts and Humanities', 'Social Sciences'],
    'Department of Library and Information Science': ['Social Sciences', 'Computer Science'],
    'Department of Pali and Buddhist Studies': ['Arts and Humanities'],
    'Department of French Studies': ['Arts and Humanities'],
    'Faculty of Arts (General)': ['Arts and Humanities'],
    
    # Social Sciences
    'Department of Economics': ['Economics, Econometrics and Finance', 'Social Sciences'],
    'Department of Political Science': ['Social Sciences'],
    'Department of Sociology': ['Social Sciences'],
    'Department of Psychology': ['Psychology', 'Social Sciences'],
    'Centre for the Study of Social Exclusion and Inclusive Policy': ['Social Sciences'],
    'Faculty of Social Sciences (General)': ['Social Sciences'],
    
    # Management & Commerce
    'Faculty of Commerce': ['Business, Management and Accounting', 'Economics, Econometrics and Finance'],
    'Institute of Management Studies': ['Business, Management and Accounting', 'Decision Sciences'],
    
    # Law & Education
    'Faculty of Law': ['Social Sciences'],
    'Faculty of Education': ['Social Sciences'],
    
    # Performing & Visual Arts
    'Faculty of Performing Arts': ['Arts and Humanities'],
    'Faculty of Visual Arts': ['Arts and Humanities'],
    
    # Engineering / Tech
    'Department of Metallurgical Engineering': ['Materials Science', 'Engineering'],
    'Department of Ceramic Engineering': ['Materials Science', 'Engineering'],
    'Department of Chemical Engineering': ['Chemical Engineering', 'Chemistry'],
    'Department of Mining Engineering': ['Engineering', 'Earth and Planetary Sciences'],
    'Department of Mechanical Engineering': ['Engineering'],
    'Department of Electrical Engineering': ['Engineering', 'Energy'],
    'Department of Electronics Engineering': ['Engineering', 'Computer Science'],
    'Department of Civil Engineering': ['Engineering', 'Environmental Science'],
    'School of Materials Science and Technology': ['Materials Science', 'Physics and Astronomy', 'Chemistry'],
    'School of Biochemical Engineering': ['Chemical Engineering', 'Biochemistry, Genetics and Molecular Biology'],
    'School of Biomedical Engineering': ['Engineering', 'Medicine']
}

# Domain mapping for Subject Areas
SUBJECT_TO_DOMAIN = {
    'Physics and Astronomy': 'Physical Sciences & Materials',
    'Materials Science': 'Physical Sciences & Materials',
    'Mathematics': 'Physical Sciences & Materials',
    'Chemistry': 'Chemical Sciences & Molecular Engineering',
    'Chemical Engineering': 'Chemical Sciences & Molecular Engineering',
    'Medicine': 'Medical & Health Sciences',
    'Pharmacology, Toxicology and Pharmaceutics': 'Medical & Health Sciences',
    'Immunology and Microbiology': 'Medical & Health Sciences',
    'Neuroscience': 'Medical & Health Sciences',
    'Dentistry': 'Medical & Health Sciences',
    'Nursing': 'Medical & Health Sciences',
    'Health Professions': 'Medical & Health Sciences',
    'Agricultural and Biological Sciences': 'Biological, Agricultural & Life Sciences',
    'Biochemistry, Genetics and Molecular Biology': 'Biological, Agricultural & Life Sciences',
    'Veterinary': 'Biological, Agricultural & Life Sciences',
    'Engineering': 'Engineering, Computing & Technology',
    'Computer Science': 'Engineering, Computing & Technology',
    'Energy': 'Engineering, Computing & Technology',
    'Decision Sciences': 'Engineering, Computing & Technology',
    'Environmental Science': 'Environmental, Earth & Climate Sciences',
    'Earth and Planetary Sciences': 'Environmental, Earth & Climate Sciences',
    'Social Sciences': 'Social Sciences, Humanities & Management',
    'Arts and Humanities': 'Social Sciences, Humanities & Management',
    'Business, Management and Accounting': 'Social Sciences, Humanities & Management',
    'Economics, Econometrics and Finance': 'Social Sciences, Humanities & Management',
    'Psychology': 'Social Sciences, Humanities & Management'
}

subj_counts = Counter()
domain_counts = Counter()
unclassified = 0

for _, row in df.iterrows():
    depts = str(row['Mapped_Departments']).split(';')
    subjs = set()
    for d in depts:
        d = d.strip()
        if d in DEPT_TO_SUBJECTS:
            for s in DEPT_TO_SUBJECTS[d]:
                subjs.add(s)
    
    # If not mapped via dept, check institute
    if not subjs:
        insts = str(row['Mapped_Institutes']).split(';')
        for inst in insts:
            inst = inst.strip()
            if 'Medical' in inst:
                subjs.add('Medicine')
            elif 'Science' in inst:
                subjs.add('Chemistry')
                subjs.add('Physics and Astronomy')
            elif 'Agricultural' in inst:
                subjs.add('Agricultural and Biological Sciences')
            elif 'Arts' in inst or 'Humanities' in inst:
                subjs.add('Arts and Humanities')
            elif 'Social' in inst:
                subjs.add('Social Sciences')
            elif 'Environment' in inst:
                subjs.add('Environmental Science')
            elif 'Commerce' in inst or 'Management' in inst:
                subjs.add('Business, Management and Accounting')
    
    # If still not mapped, fallback to Journal title heuristics
    if not subjs:
        j = str(row['Journal']).lower()
        if any(w in j for w in ['phys', 'optic', 'astron', 'nuclear']):
            subjs.add('Physics and Astronomy')
        elif any(w in j for w in ['chem', 'catalys']):
            subjs.add('Chemistry')
        elif any(w in j for w in ['med', 'clinic', 'surg', 'pediatr', 'pathol', 'canc', 'oncol', 'health']):
            subjs.add('Medicine')
        elif any(w in j for w in ['bio', 'botan', 'zool', 'plant', 'genet', 'ecol', 'microbiol']):
            subjs.add('Agricultural and Biological Sciences')
        elif any(w in j for w in ['pharm', 'drug', 'toxicol']):
            subjs.add('Pharmacology, Toxicology and Pharmaceutics')
        elif any(w in j for w in ['engin', 'mater', 'metall', 'ceram']):
            subjs.add('Materials Science')
            subjs.add('Engineering')
        elif any(w in j for w in ['comput', 'inform', 'ai ', 'software']):
            subjs.add('Computer Science')
        elif any(w in j for w in ['environ', 'pollut', 'geol', 'geophys', 'earth']):
            subjs.add('Environmental Science')
        else:
            subjs.add('Multidisciplinary')
            
    if not subjs:
        unclassified += 1
    else:
        for s in subjs:
            subj_counts[s] += 1
            domain = SUBJECT_TO_DOMAIN.get(s, 'Multidisciplinary')
            domain_counts[domain] += 1

print(f"\nTotal records processed: {len(df):,}")
print(f"Unclassified records: {unclassified}")
print("\n--- SUBJECT AREAS RANKING ---")
for s, c in subj_counts.most_common():
    print(f"  {s}: {c:,} publications ({c/len(df)*100:.2f}%)")

print("\n--- RESEARCH DOMAINS RANKING ---")
for d, c in domain_counts.most_common():
    print(f"  {d}: {c:,} publications ({c/len(df)*100:.2f}%)")

conn.close()
