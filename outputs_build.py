from docx import Document
from docx.shared import Inches, Pt, RGBColor
from pathlib import Path
p=Path('outputs'); p.mkdir(exist_ok=True)
d=Document(); s=d.sections[0]; s.top_margin=Inches(.8); s.bottom_margin=Inches(.8)
normal=d.styles['Normal']; normal.font.name='Calibri'; normal.font.size=Pt(11); normal.paragraph_format.space_after=Pt(8)
for name in ['Title','Heading 1','Heading 2']:
 d.styles[name].font.color.rgb=RGBColor(0,0,0)
d.add_paragraph('Thesis Supervision Plan','Title')
d.add_paragraph('This plan sets out the thesis details, supervision arrangements, completion target and intended grade for Samith Binda Pantho’s master’s thesis.')
def h(t): d.add_paragraph(t,'Heading 1')
def field(k,v):
 p=d.add_paragraph(); p.add_run(k+': ').bold=True; p.add_run(v)
h('Student details')
field('Name','Samith Binda Pantho')
field('Degree programme','Master’s in Software, Web and Cloud')
field('Email','samith.pantho@tuni.fi')
h('Thesis details')
field('Topic','Arrowmapper: Ontology-driven Data Templates for Industrial Equipment, Validated, Versioned and Comparable Across Companies')
field('Language of writing','English')
field('Estimated completion','Within November 2026')
h('Supervision arrangements')
field('Supervisors','David Hästbacka and Katriina Vartiainen')
d.add_paragraph('Supervision meetings will be held as needed, generally once per month. Additional meetings may be arranged when guidance is needed or to support completion of the thesis. Specific meeting dates will be agreed with the supervisors.')
h('Target grade')
d.add_paragraph('The target grade for the thesis is 4–5. This target will guide the standard of the research, implementation, evaluation and written presentation.')
d.core_properties.author='Samith Binda Pantho'; d.core_properties.title='Thesis Supervision Plan'
d.save(p/'Supervision_Plan_Samith_Binda_Pantho.docx')
