import json
import os
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

DARK="1A1A2E"; ACCENT="4361EE"; POSITIVE="27AE60"; NEGATIVE="E74C3C"
NEUTRAL="95A5A6"; LIGHT_GRAY="F5F5F5"; WHITE="FFFFFF"; HEADER_TEXT="FFFFFF"
APP_COLORS={"Ring":"E74C3C","Arlo":"3498DB","SimpliSafe":"27AE60","ADT":"F39C12","Abode":"9B59B6"}

def hs(cell,bg=ACCENT):
    cell.font=Font(name="Arial",bold=True,color=HEADER_TEXT,size=11)
    cell.fill=PatternFill("solid",start_color=bg)
    cell.alignment=Alignment(horizontal="center",vertical="center",wrap_text=True)

def cs(cell,bold=False,color="000000",bg=None,align="left"):
    cell.font=Font(name="Arial",bold=bold,color=color,size=10)
    if bg: cell.fill=PatternFill("solid",start_color=bg)
    cell.alignment=Alignment(horizontal=align,vertical="center",wrap_text=True)

def tb():
    s=Side(style="thin",color="DDDDDD")
    return Border(left=s,right=s,top=s,bottom=s)

def sheet_reviews(wb,reviews):
    ws=wb.create_sheet("📋 Reviews")
    headers=["ID","App","Loja","Autor","Rating","Título","Review","Data","Curtidas","Coletado em"]
    for col,h in enumerate(headers,1):
        hs(ws.cell(row=1,column=col,value=h))
    store_map={"google_play":"Google Play","apple_store":"Apple Store"}
    for row,r in enumerate(reviews,2):
        rating=int(r.get("rating",0)); app=r.get("app","")
        vals=[r.get("id",""),app,store_map.get(r.get("store",""),r.get("store","")),
              r.get("author",""),rating,r.get("title",""),r.get("content",""),
              r.get("date",""),r.get("thumbs_up",0),r.get("collected_at","")[:10]]
        bg=LIGHT_GRAY if row%2==0 else WHITE
        for col,val in enumerate(vals,1):
            cell=ws.cell(row=row,column=col,value=val); cs(cell,bg=bg); cell.border=tb()
        rc=ws.cell(row=row,column=5)
        rc.font=Font(name="Arial",bold=True,color=POSITIVE if rating>=4 else (NEGATIVE if rating<=2 else "E67E22"),size=10)
        rc.alignment=Alignment(horizontal="center",vertical="center")
        ws.cell(row=row,column=2).font=Font(name="Arial",bold=True,color=APP_COLORS.get(app,"333333"),size=10)
    for col,w in zip("ABCDEFGHIJ",[14,12,14,16,8,28,55,12,10,14]): ws.column_dimensions[col].width=w
    for row in range(2,len(reviews)+2): ws.row_dimensions[row].height=40
    ws.freeze_panes="A2"; ws.auto_filter.ref=f"A1:J{len(reviews)+1}"

def sheet_summary(wb,app_metrics):
    ws=wb.create_sheet("📊 Resumo por App")
    ws.merge_cells("A1:K1"); t=ws["A1"]
    t.value="RESUMO COMPETITIVO — APPS DE SEGURANÇA RESIDENCIAL"
    t.font=Font(name="Arial",bold=True,color=HEADER_TEXT,size=13)
    t.fill=PatternFill("solid",start_color=DARK); t.alignment=Alignment(horizontal="center",vertical="center")
    headers=["App","Total Reviews","Rating Médio","★5","★4","★3","★2","★1","Positivas","Neutras","Negativas"]
    for col,h in enumerate(headers,1): hs(ws.cell(row=2,column=col,value=h))
    apps=sorted(app_metrics.keys(),key=lambda a:app_metrics[a]["avg_rating"],reverse=True)
    for row,app in enumerate(apps,3):
        m=app_metrics[app]; rd=m.get("rating_distribution",{}); s=m["sentiment"]
        color=APP_COLORS.get(app,"333333"); bg=LIGHT_GRAY if row%2==0 else WHITE
        vals=[app,m["total_reviews"],m["avg_rating"],rd.get(5,0),rd.get(4,0),rd.get(3,0),rd.get(2,0),rd.get(1,0),s["positive"],s["neutral"],s["negative"]]
        for col,val in enumerate(vals,1):
            cell=ws.cell(row=row,column=col,value=val); cs(cell,bg=bg,align="center"); cell.border=tb()
        ac=ws.cell(row=row,column=1); ac.font=Font(name="Arial",bold=True,color=color,size=11); ac.alignment=Alignment(horizontal="left",vertical="center")
        avg=m["avg_rating"]; rc=ws.cell(row=row,column=3)
        rc.font=Font(name="Arial",bold=True,color=POSITIVE if avg>=4 else (NEGATIVE if avg<3 else "E67E22"),size=11)
    for col,w in zip("ABCDEFGHIJK",[16,14,14,8,8,8,8,8,12,12,12]): ws.column_dimensions[col].width=w
    ws.freeze_panes="A3"

def sheet_keywords(wb,app_metrics):
    ws=wb.create_sheet("🔑 Palavras-Chave")
    col=1
    for app,m in app_metrics.items():
        kws=m.get("top_keywords",[])[:12]; color=APP_COLORS.get(app,ACCENT)
        h=ws.cell(row=1,column=col,value=app)
        h.font=Font(name="Arial",bold=True,color=HEADER_TEXT,size=11)
        h.fill=PatternFill("solid",start_color=color); h.alignment=Alignment(horizontal="center",vertical="center")
        ws.merge_cells(start_row=1,start_column=col,end_row=1,end_column=col+1)
        for sub,txt in [(ws.cell(row=2,column=col),"Palavra"),(ws.cell(row=2,column=col+1),"Score")]: hs(sub,bg=DARK)
        for row,(word,score) in enumerate(kws,3):
            bg=LIGHT_GRAY if row%2==0 else WHITE
            wc=ws.cell(row=row,column=col,value=word); sc=ws.cell(row=row,column=col+1,value=round(score,2))
            cs(wc,bg=bg,bold=(row==3)); cs(sc,bg=bg,align="center")
            wc.border=tb(); sc.border=tb()
            if row==3: wc.font=Font(name="Arial",bold=True,color=color,size=10)
        ws.column_dimensions[get_column_letter(col)].width=20
        ws.column_dimensions[get_column_letter(col+1)].width=12
        col+=3

def sheet_topics(wb,topics):
    if not topics: return
    ws=wb.create_sheet("🗺️ Tópicos")
    ws.merge_cells("A1:J1"); t=ws["A1"]
    t.value="TÓPICOS IDENTIFICADOS POR IA (LDA)"; t.font=Font(name="Arial",bold=True,color=HEADER_TEXT,size=12)
    t.fill=PatternFill("solid",start_color=DARK); t.alignment=Alignment(horizontal="center",vertical="center")
    colors=["4361EE","E74C3C","27AE60","F39C12","9B59B6"]
    for i,topic in enumerate(topics):
        col=i*2+1; color=colors[i%len(colors)]
        h=ws.cell(row=2,column=col,value=f"Tópico {topic['topic_id']}")
        h.font=Font(name="Arial",bold=True,color=HEADER_TEXT,size=11)
        h.fill=PatternFill("solid",start_color=color); h.alignment=Alignment(horizontal="center",vertical="center")
        ws.merge_cells(start_row=2,start_column=col,end_row=2,end_column=col+1)
        for row,word in enumerate(topic["keywords"],3):
            cell=ws.cell(row=row,column=col,value=word)
            cell.font=Font(name="Arial",bold=(row==3),color=color if row==3 else "333333",size=10)
            cell.fill=PatternFill("solid",start_color=LIGHT_GRAY if row%2==0 else WHITE)
            cell.alignment=Alignment(horizontal="left",vertical="center"); cell.border=tb()
            ws.merge_cells(start_row=row,start_column=col,end_row=row,end_column=col+1)
        ws.column_dimensions[get_column_letter(col)].width=18

def main():
    print("📊 Carregando dados...")
    with open("data/reviews_raw.json",encoding="utf-8") as f: reviews=json.load(f)
    with open("data/analysis.json",encoding="utf-8") as f: analysis=json.load(f)
    app_metrics=analysis["app_metrics"]; topics=analysis.get("global_topics",[])
    print(f"   {len(reviews)} reviews | {len(app_metrics)} apps")
    wb=Workbook(); wb.remove(wb.active)
    print("📝 Criando abas...")
    sheet_summary(wb,app_metrics); sheet_reviews(wb,reviews)
    sheet_keywords(wb,app_metrics); sheet_topics(wb,topics)
    os.makedirs("report",exist_ok=True); output="report/review_miner.xlsx"
    wb.save(output)
    print(f"\n✅ Planilha gerada!\n   📁 {output} ({os.path.getsize(output)/1024:.1f} KB)")
    print(f"   📋 Abas: Resumo | Reviews | Palavras-Chave | Tópicos")
    print(f"\n💡 Para abrir: open {output}")

if __name__=="__main__": main()
