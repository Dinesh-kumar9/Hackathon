from pptx import Presentation

prs = Presentation(r'd:\hack\travel-disruption-agent\69b3fa690ad2c_IIITS_IdeaVerse26_hackathon.pptx')

with open(r'd:\hack\travel-disruption-agent\pptx_content.txt', 'w', encoding='utf-8') as f:
    f.write(f'Total slides: {len(prs.slides)}\n\n')
    for i, slide in enumerate(prs.slides):
        f.write(f'=== SLIDE {i+1} ===\n')
        layout_name = slide.slide_layout.name if slide.slide_layout else 'Unknown'
        f.write(f'Layout: {layout_name}\n')
        for shape in slide.shapes:
            if shape.has_text_frame:
                for para in shape.text_frame.paragraphs:
                    text = para.text.strip()
                    if text:
                        f.write(f'  {text}\n')
            if shape.has_table:
                table = shape.table
                for row in table.rows:
                    row_text = []
                    for cell in row.cells:
                        row_text.append(cell.text.strip())
                    f.write(f'  TABLE ROW: {" | ".join(row_text)}\n')
        f.write('\n')

print('Done! Output saved to pptx_content.txt')
