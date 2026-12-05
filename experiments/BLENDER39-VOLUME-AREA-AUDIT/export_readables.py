"""Convenience workbook and one-page Chinese PDF; CSVs remain the numerical authority."""
import csv
import html
import math
from pathlib import Path
import re

from openpyxl import Workbook
from openpyxl.styles import Font,PatternFill,Alignment
from openpyxl.utils import get_column_letter
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle

ROOT=Path(__file__).resolve().parent

def main():
    wb=Workbook();wb.remove(wb.active)
    for name,file in [('逐组39行','GROUP_RESULTS.csv'),('误差汇总','ERROR_SUMMARY.csv'),('设计GT','DESIGN_GT.csv'),('低高度诊断','LOW_HEIGHT_DIAGNOSTIC.csv'),('面积35组补充','AREA_ALL_HERO_RESULTS.csv')]:
        ws=wb.create_sheet(name)
        with (ROOT/'results'/file).open() as stream:
            rows=list(csv.reader(stream))
        for i,row in enumerate(rows):
            converted=[]
            for cell in row:
                if i==0 or cell in ['True','False','nan']:
                    converted.append(cell);continue
                try:converted.append(float(cell) if math.isfinite(float(cell)) else cell)
                except ValueError:converted.append(cell)
            ws.append(converted)
        ws.freeze_panes='D2';ws.auto_filter.ref=ws.dimensions
        for cell in ws[1]:cell.font=Font(bold=True,color='FFFFFF');cell.fill=PatternFill('solid',fgColor='006D77');cell.alignment=Alignment(wrap_text=True)
        ws.row_dimensions[1].height=45
        for j in range(1,ws.max_column+1):ws.column_dimensions[get_column_letter(j)].width=20 if j>3 else 48
    wb.save(ROOT/'results/AUDIT_TABLES.xlsx')
    pdfmetrics.registerFont(UnicodeCIDFont('STSong-Light'))
    style=ParagraphStyle('body',fontName='STSong-Light',fontSize=9.3,leading=14,wordWrap='CJK',spaceAfter=6)
    title=ParagraphStyle('title',parent=style,fontSize=15,leading=21,spaceAfter=10)
    small=ParagraphStyle('table',parent=style,fontSize=8.2,leading=11,spaceAfter=0)
    text=(ROOT/'CONCLUSION_ZH.md').read_text();story=[];table=[]
    def plain(line):
        line=re.sub(r'\[([^]]+)\]\([^)]+\)',r'\1',line)
        return html.escape(line.replace('**','').replace('`','').replace('³','^3').replace('²','^2').replace('−','-'))
    def flush():
        if not table:return
        data=[[Paragraph(plain(c),small) for c in row] for row in table]
        t=Table(data,colWidths=[150,72,92,72,92],repeatRows=1)
        t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#DFEEF0')),('GRID',(0,0),(-1,-1),.4,colors.HexColor('#A3B6B9')),('VALIGN',(0,0),(-1,-1),'MIDDLE'),('BOTTOMPADDING',(0,0),(-1,-1),6),('TOPPADDING',(0,0),(-1,-1),6)]))
        story.extend([t,Spacer(1,10)]);table.clear()
    for line in text.splitlines():
        if line.startswith('|'):
            if not re.fullmatch(r'[|\s:\-]+',line):table.append([c.strip() for c in line.strip('|').split('|')])
            continue
        flush()
        if line.strip():story.append(Paragraph(plain(line.lstrip('# ')),title if line.startswith('# ') else style))
    flush()
    SimpleDocTemplate(str(ROOT/'results/CONCLUSION_ZH.pdf'),pagesize=A4,rightMargin=30,leftMargin=30,topMargin=27,bottomMargin=27,title='39组Blender体积面积独立复算',author='BLENDER39-VOLUME-AREA-AUDIT').build(story)
    print('Wrote workbook and Chinese conclusion PDF')

if __name__=='__main__':main()
