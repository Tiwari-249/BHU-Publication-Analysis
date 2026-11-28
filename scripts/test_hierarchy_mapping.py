import pandas as pd
import re
from collections import Counter

f1 = 'BHU 1903-2012.csv'
f2 = 'BHU 2013-2022.csv'
f3 = 'BHU 2023-2027.csv'

print("Loading datasets...")
df1 = pd.read_csv(f1, low_memory=False)
df2 = pd.read_csv(f2, low_memory=False)
df3 = pd.read_csv(f3, low_memory=False)

df = pd.concat([df1, df2, df3], ignore_index=True)
print(f"Total rows: {len(df)}")

# Regex patterns for departments and institutes
dept_rules = [
    # IoS
    (r'physics', 'Department of Physics', 'Institute of Science'),
    (r'chemistry|chemical laboratories', 'Department of Chemistry', 'Institute of Science'),
    (r'zoology', 'Department of Zoology', 'Institute of Science'),
    (r'botany', 'Department of Botany', 'Institute of Science'),
    (r'mathematics|mathematical sciences', 'Department of Mathematics', 'Institute of Science'),
    (r'biochemistry', 'Department of Biochemistry', 'Institute of Science'),
    (r'geology|petrology', 'Department of Geology', 'Institute of Science'),
    (r'geophysics', 'Department of Geophysics', 'Institute of Science'),
    (r'statistics', 'Department of Statistics', 'Institute of Science'),
    (r'computer science(?! and engineering)', 'Department of Computer Science', 'Institute of Science'),
    (r'molecular and human genetics|human genetics', 'Department of Molecular and Human Genetics', 'Institute of Science'),
    (r'biotechnology', 'School of Biotechnology', 'Institute of Science'),
    (r'bioinformatics', 'Centre for Bioinformatics', 'Institute of Science'),
    (r'genetic disorders', 'Centre for Genetic Disorders', 'Institute of Science'),
    
    # IAS
    (r'mycology and plant pathology|plant pathology', 'Department of Mycology and Plant Pathology', 'Institute of Agricultural Sciences'),
    (r'agronomy', 'Department of Agronomy', 'Institute of Agricultural Sciences'),
    (r'genetics and plant breeding|plant breeding', 'Department of Genetics and Plant Breeding', 'Institute of Agricultural Sciences'),
    (r'soil science|agricultural chemistry', 'Department of Soil Science and Agricultural Chemistry', 'Institute of Agricultural Sciences'),
    (r'horticulture', 'Department of Horticulture', 'Institute of Agricultural Sciences'),
    (r'entomology', 'Department of Entomology and Agricultural Zoology', 'Institute of Agricultural Sciences'),
    (r'agricultural economics', 'Department of Agricultural Economics', 'Institute of Agricultural Sciences'),
    (r'extension education', 'Department of Extension Education', 'Institute of Agricultural Sciences'),
    (r'plant physiology', 'Department of Plant Physiology', 'Institute of Agricultural Sciences'),
    (r'animal husbandry|dairy science|food technology', 'Department of Dairy Science and Food Technology', 'Institute of Agricultural Sciences'),
    (r'farm engineering|agricultural engineering', 'Department of Farm Engineering', 'Institute of Agricultural Sciences'),

    # IMS - Medicine & Specialties
    (r'medicinal chemistry', 'Department of Medicinal Chemistry', 'Institute of Medical Sciences'),
    (r'general medicine|\bmedicine\b', 'Department of Medicine', 'Institute of Medical Sciences'),
    (r'pediatrics|paediatrics', 'Department of Pediatrics', 'Institute of Medical Sciences'),
    (r'general surgery|\bsurgery\b(?! oncology| plastic| pediatric| neuro| cardio)', 'Department of General Surgery', 'Institute of Medical Sciences'),
    (r'pathology(?! and plant)', 'Department of Pathology', 'Institute of Medical Sciences'),
    (r'microbiology', 'Department of Microbiology', 'Institute of Medical Sciences'),
    (r'pharmacology', 'Department of Pharmacology', 'Institute of Medical Sciences'),
    (r'community medicine|preventive and social medicine', 'Department of Community Medicine', 'Institute of Medical Sciences'),
    (r'anatomy', 'Department of Anatomy', 'Institute of Medical Sciences'),
    (r'physiology(?! and plant)', 'Department of Physiology', 'Institute of Medical Sciences'),
    (r'obstetrics|gynaecology|gynecology', 'Department of Obstetrics and Gynaecology', 'Institute of Medical Sciences'),
    (r'orthop[ae]dics', 'Department of Orthopaedics', 'Institute of Medical Sciences'),
    (r'ophthalmology|eye hospital', 'Department of Ophthalmology', 'Institute of Medical Sciences'),
    (r'otolaryngology|ent\b', 'Department of Otolaryngology (ENT)', 'Institute of Medical Sciences'),
    (r'anaesthesiology|anesthesiology|anaesthesia', 'Department of Anaesthesiology', 'Institute of Medical Sciences'),
    (r'radiodiagnosis|imaging', 'Department of Radiodiagnosis', 'Institute of Medical Sciences'),
    (r'radiotherapy|radiation medicine', 'Department of Radiotherapy', 'Institute of Medical Sciences'),
    (r'dermatology|venereology', 'Department of Dermatology and Venereology', 'Institute of Medical Sciences'),
    (r'psychiatry', 'Department of Psychiatry', 'Institute of Medical Sciences'),
    (r'neurology(?! surgery)', 'Department of Neurology', 'Institute of Medical Sciences'),
    (r'neurosurgery|neuro-surgery', 'Department of Neurosurgery', 'Institute of Medical Sciences'),
    (r'cardiology', 'Department of Cardiology', 'Institute of Medical Sciences'),
    (r'cardiothoracic', 'Department of Cardiothoracic Surgery', 'Institute of Medical Sciences'),
    (r'nephrology', 'Department of Nephrology', 'Institute of Medical Sciences'),
    (r'urology', 'Department of Urology', 'Institute of Medical Sciences'),
    (r'gastroenterology', 'Department of Gastroenterology', 'Institute of Medical Sciences'),
    (r'surgical oncology|surgical.*cancer', 'Department of Surgical Oncology', 'Institute of Medical Sciences'),
    (r'medical oncology|oncology', 'Department of Oncology', 'Institute of Medical Sciences'),
    (r'endocrinology', 'Department of Endocrinology and Metabolism', 'Institute of Medical Sciences'),
    (r'forensic medicine', 'Department of Forensic Medicine', 'Institute of Medical Sciences'),
    (r'biophysics', 'Department of Biophysics', 'Institute of Medical Sciences'),
    (r'plastic surgery', 'Department of Plastic Surgery', 'Institute of Medical Sciences'),
    (r'pediatric surgery', 'Department of Pediatric Surgery', 'Institute of Medical Sciences'),
    (r'pulmonary medicine|tuberculosis|chest disease', 'Department of Pulmonary Medicine', 'Institute of Medical Sciences'),
    (r'experimental medicine and surgery|cems', 'Centre of Experimental Medicine and Surgery', 'Institute of Medical Sciences'),

    # IMS - Ayurveda
    (r'dravyaguna', 'Department of Dravyaguna', 'Institute of Medical Sciences'),
    (r'kayachikitsa', 'Department of Kayachikitsa', 'Institute of Medical Sciences'),
    (r'shalya tantra', 'Department of Shalya Tantra', 'Institute of Medical Sciences'),
    (r'shalakya tantra', 'Department of Shalakya Tantra', 'Institute of Medical Sciences'),
    (r'prasuti tantra', 'Department of Prasuti Tantra', 'Institute of Medical Sciences'),
    (r'kaumarbhritya', 'Department of Kaumarbhritya', 'Institute of Medical Sciences'),
    (r'kriya sharir', 'Department of Kriya Sharir', 'Institute of Medical Sciences'),
    (r'rachana sharir', 'Department of Rachana Sharir', 'Institute of Medical Sciences'),
    (r'rasa shastra|rasashastra', 'Department of Rasa Shastra', 'Institute of Medical Sciences'),
    (r'samhita|siddhanta', 'Department of Samhita and Siddhanta', 'Institute of Medical Sciences'),
    (r'swasthavritta|yoga', 'Department of Swasthavritta and Yoga', 'Institute of Medical Sciences'),
    (r'ayurveda', 'Faculty of Ayurveda (General)', 'Institute of Medical Sciences'),

    # IMS - Dental & Nursing
    (r'dental|dentistry|prosthodontics|periodontics|orthodontics|endodontics|maxillofacial', 'Faculty of Dental Sciences', 'Institute of Medical Sciences'),
    (r'nursing', 'College of Nursing', 'Institute of Medical Sciences'),

    # IESD
    (r'environment and sustainable development|environmental science|environmental studies|iesd', 'Department of Environmental Science', 'Institute of Environment and Sustainable Development'),

    # Engineering / Tech (IIT-BHU / Historical IT-BHU)
    (r'metallurg', 'Department of Metallurgical Engineering', 'IIT (BHU) / Institute of Technology'),
    (r'materials science', 'School of Materials Science and Technology', 'IIT (BHU) / Institute of Technology'),
    (r'pharmaceutic|pharmacy|pharmaceutical', 'Department of Pharmaceutical Engineering and Technology', 'IIT (BHU) / Institute of Technology'),
    (r'chemical engineering|chemical technology', 'Department of Chemical Engineering', 'IIT (BHU) / Institute of Technology'),
    (r'ceramic', 'Department of Ceramic Engineering', 'IIT (BHU) / Institute of Technology'),
    (r'civil engineering', 'Department of Civil Engineering', 'IIT (BHU) / Institute of Technology'),
    (r'electrical engineering', 'Department of Electrical Engineering', 'IIT (BHU) / Institute of Technology'),
    (r'electronics engineering', 'Department of Electronics Engineering', 'IIT (BHU) / Institute of Technology'),
    (r'mechanical engineering', 'Department of Mechanical Engineering', 'IIT (BHU) / Institute of Technology'),
    (r'mining engineering', 'Department of Mining Engineering', 'IIT (BHU) / Institute of Technology'),
    (r'computer science and engineering|computer engineering', 'Department of Computer Science and Engineering', 'IIT (BHU) / Institute of Technology'),
    (r'biochemical engineering', 'School of Biochemical Engineering', 'IIT (BHU) / Institute of Technology'),
    (r'biomedical engineering', 'School of Biomedical Engineering', 'IIT (BHU) / Institute of Technology'),

    # Arts & Social Sciences
    (r'geography', 'Department of Geography', 'Faculty of Arts'),
    (r'psychology', 'Department of Psychology', 'Faculty of Social Sciences'),
    (r'economics', 'Department of Economics', 'Faculty of Social Sciences'),
    (r'sociology', 'Department of Sociology', 'Faculty of Social Sciences'),
    (r'political science', 'Department of Political Science', 'Faculty of Social Sciences'),
    (r'history(?! of art)', 'Department of History', 'Faculty of Social Sciences'),
    (r'history of art', 'Department of History of Art', 'Faculty of Arts'),
    (r'english', 'Department of English', 'Faculty of Arts'),
    (r'hindi', 'Department of Hindi', 'Faculty of Arts'),
    (r'sanskrit(?! vidya)', 'Department of Sanskrit', 'Faculty of Arts'),
    (r'philosophy', 'Department of Philosophy', 'Faculty of Arts'),
    (r'ancient indian history|aihc', 'Department of AIHC and Archaeology', 'Faculty of Arts'),
    (r'linguistics', 'Department of Linguistics', 'Faculty of Arts'),
    (r'library and information science|library science', 'Department of Library and Information Science', 'Faculty of Arts'),
    (r'physical education', 'Department of Physical Education', 'Faculty of Arts'),
    (r'journalism|mass communication', 'Department of Journalism and Mass Communication', 'Faculty of Arts'),
    (r'commerce', 'Department of Commerce', 'Faculty of Commerce'),
    (r'law|law school', 'Faculty of Law', 'Faculty of Law'),
    (r'management studies|fms', 'Institute of Management Studies', 'Institute of Management Studies'),
    (r'education', 'Faculty of Education', 'Faculty of Education'),
    (r'visual arts|painting|applied art|sculpture', 'Faculty of Visual Arts', 'Faculty of Visual Arts'),
    (r'performing arts|music|dance', 'Faculty of Performing Arts', 'Faculty of Performing Arts'),
    (r'sanskrit vidya|svdv|dharmashastra|jyotish|veda', 'Faculty of SVDV', 'Faculty of Sanskrit Vidya Dharma Vijnan'),
    (r'mahila mahavidyalaya|mmv', 'Mahila Mahavidyalaya (MMV)', 'Mahila Mahavidyalaya'),
]

# Compile patterns
compiled_rules = [(re.compile(p, re.IGNORECASE), dept, inst) for p, dept, inst in dept_rules]

bhu_kw = re.compile(r'banaras hindu university|\bbhu\b|varanasi.*india|kashi hindu vishwavidyalaya|institute of medical sciences|institute of science|institute of agricultural sciences|institute of technology.*bhu|iit.*bhu', re.IGNORECASE)

mapped_depts = Counter()
mapped_insts = Counter()
pubs_with_at_least_one_bhu_dept = 0
unmatched_bhu_affils = Counter()

for aff_text in df['Affiliations'].dropna():
    parts = [p.strip() for p in str(aff_text).split(';')]
    found_bhu = False
    depts_in_pub = set()
    insts_in_pub = set()
    
    for p in parts:
        if bhu_kw.search(p):
            found_bhu = True
            matched = False
            for pat, dname, iname in compiled_rules:
                if pat.search(p):
                    depts_in_pub.add(dname)
                    insts_in_pub.add(iname)
                    matched = True
                    break
            if not matched:
                # Capture unmapped BHU phrase
                unmatched_bhu_affils[p[:60]] += 1
                
    if depts_in_pub:
        pubs_with_at_least_one_bhu_dept += 1
        for d in depts_in_pub:
            mapped_depts[d] += 1
        for i in insts_in_pub:
            mapped_insts[i] += 1

print(f"\nPublications with at least one identified BHU department: {pubs_with_at_least_one_bhu_dept} of {len(df)} ({pubs_with_at_least_one_bhu_dept/len(df)*100:.2f}%)")
print(f"\nTop 25 Departments by publication count:")
for d, cnt in mapped_depts.most_common(25):
    print(f"  {cnt:5d} : {d}")

print(f"\nTop Institutes by publication count:")
for i, cnt in mapped_insts.most_common(15):
    print(f"  {cnt:5d} : {i}")

print(f"\nTop unmapped BHU affiliations sample:")
for p, cnt in unmatched_bhu_affils.most_common(10):
    print(f"  {cnt:5d} : {p}")
