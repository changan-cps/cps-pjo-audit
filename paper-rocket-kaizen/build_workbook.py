import sys, random
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side, Protection
from openpyxl.formatting.rule import FormulaRule
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.workbook.defined_name import DefinedName
from openpyxl.utils import get_column_letter as L, column_index_from_string as CI
from openpyxl.chart import BarChart, Reference
from openpyxl.chart.series import SeriesLabel
from openpyxl.chart.data_source import StrRef
from openpyxl.comments import Comment

OUT = sys.argv[1]
DEMO = len(sys.argv) > 2 and sys.argv[2] == "demo"
MAXT = 30
R0, R1 = 12, 12 + MAXT - 1          # data rows 12..41
TS = "'Team Score'"

# ---------- palette ----------
NAVY, BLUE, YEL = "1F3864", "2E75B6", "FFC000"
F_IN = "FFE699"; F_CALC = "EAF2FB"; IN_HDR = "ED7D31"
_med = Side(style="medium", color="BF8F00")
IN_BOX = Border(left=_med, right=_med, top=Side(style="thin", color="BF8F00"), bottom=Side(style="thin", color="BF8F00"))
GREEN, LGREEN, LYEL, RED = "C6EFCE", "E2F0D9", "FFEB9C", "FFC7CE"
GOLD, SILVER, BRONZE = "FFD966", "D9D9D9", "F4B183"
FONT = "Tahoma"  # Tahoma renders Thai reliably on Windows/Mac

def fill(c): return PatternFill("solid", start_color=c, end_color=c)
def font(sz=10, b=False, c="000000", i=False): return Font(name=FONT, size=sz, bold=b, color=c, italic=i)
thin = Side(style="thin", color="A6A6A6")
BOX = Border(left=thin, right=thin, top=thin, bottom=thin)
CENTER = Alignment(horizontal="center", vertical="center", wrap_text=True)
LEFT = Alignment(horizontal="left", vertical="center", wrap_text=True)
UNLOCK = Protection(locked=False)

wb = Workbook()
wsI = wb.active; wsI.title = "Instructions"
ws = wb.create_sheet("Team Score")
wsS = wb.create_sheet("Scoreboard")
wsD = wb.create_sheet("Dashboard")
wsC = wb.create_sheet("ChartData")

def style(c, f=None, fnt=None, al=CENTER, fmt=None, border=True):
    if f: c.fill = fill(f)
    c.font = fnt or font()
    c.alignment = al
    if fmt: c.number_format = fmt
    if border: c.border = BOX

# =====================================================================
# TEAM SCORE
# =====================================================================
ws.sheet_view.showGridLines = False
ws.sheet_view.zoomScale = 90
ws.merge_cells("A1:U1"); ws["A1"] = "Paper Rocket Kaizen Challenge"
ws["A1"].font = font(22, True, "FFFFFF"); ws["A1"].fill = fill(NAVY); ws["A1"].alignment = LEFT
ws.merge_cells("A2:U2"); ws["A2"] = "Plan → Do → Check → Act   |   CHANGAN · CPS · Lean Kaizen Training"
ws["A2"].font = font(12, True, NAVY); ws["A2"].fill = fill(YEL); ws["A2"].alignment = LEFT
for c in range(1, 22):
    ws.cell(1, c).fill = fill(NAVY); ws.cell(2, c).fill = fill(YEL)
ws.row_dimensions[1].height = 36; ws.row_dimensions[2].height = 22

# Setup panel
ws.merge_cells("A4:C4"); ws["A4"] = "⚙ SETUP / CONTROL PANEL"
style(ws["A4"], BLUE, font(11, True, "FFFFFF"))
for c in "BC": ws[f"{c}4"].fill = fill(BLUE); ws[f"{c}4"].border = BOX
setup = [
    (5, "Number of Teams (1–30)", 10 if DEMO else 10, "0", True, "NumTeams"),
    (6, "Tolerance (± m)", 0.5, "0.00", True, "Tolerance"),
    (7, "Before Test Rounds", 5, "0", False, "BeforeRounds"),
    (8, "After Test Rounds", 5, "0", False, "AfterRounds"),
]
for r, lab, v, fmt, inp, name in setup:
    ws.merge_cells(f"A{r}:B{r}"); ws[f"A{r}"] = lab
    style(ws[f"A{r}"], "F2F2F2", font(10, True), LEFT); ws[f"B{r}"].border = BOX
    c = ws[f"C{r}"]; c.value = v
    style(c, F_IN if inp else F_CALC, font(12 if inp else 11, True, "0000FF" if inp else "404040"), CENTER, fmt)
    if inp: c.protection = UNLOCK; c.border = Border(left=_med, right=_med, top=_med, bottom=_med)
    wb.defined_names[name] = DefinedName(name, attr_text=f"{TS}!$C${r}")
ws["C7"].comment = Comment("Fixed by activity rule: 5 rounds.", "Kaizen")
ws["C8"].comment = Comment("Fixed by activity rule: 5 rounds.", "Kaizen")
ws.merge_cells("A9:C9"); ws["A9"] = "🎯 Target: แต่ละทีมกรอกเองในคอลัมน์ B"
style(ws["A9"], F_IN, font(10, True, "C00000"), LEFT)
for c in "BC": ws[f"{c}9"].border = BOX; ws[f"{c}9"].fill = fill(F_IN)

dv = DataValidation(type="whole", operator="between", formula1="1", formula2=str(MAXT), showErrorMessage=True,
                    errorTitle="Number of Teams", error=f"Enter a whole number 1–{MAXT}")
ws.add_data_validation(dv); dv.add("C5")
dv = DataValidation(type="decimal", operator="between", formula1="0", formula2="10", showErrorMessage=True,
                    error="Tolerance must be 0–10 m"); ws.add_data_validation(dv); dv.add("C6")

# Live status
ws.merge_cells("E4:K4"); ws["E4"] = "📊 LIVE STATUS"; style(ws["E4"], BLUE, font(11, True, "FFFFFF"))
for c in range(6, 12): ws.cell(4, c).fill = fill(BLUE); ws.cell(4, c).border = BOX
status = [
    (5, "Active Teams", "=NumTeams", "0"),
    (6, "Teams with Before data", f'=COUNT($N${R0}:$N${R1})', "0"),
    (7, "Teams with After data", f'=COUNT($AG${R0}:$AG${R1})', "0"),
    (8, "Teams Ranked", f'=COUNT($BE${R0}:$BE${R1})', "0"),
    (9, "Teams missing Target ⚠", f'=COUNTIFS($BF${R0}:$BF${R1},1,$B${R0}:$B${R1},"")', "0"),
]
for r, lab, f, fmt in status:
    ws.merge_cells(f"E{r}:I{r}"); ws[f"E{r}"] = lab; style(ws[f"E{r}"], "F2F2F2", font(10, True), LEFT)
    for c in range(6, 10): ws.cell(r, c).border = BOX
    ws.merge_cells(f"J{r}:K{r}"); ws[f"J{r}"] = f; style(ws[f"J{r}"], F_CALC, font(11, True), CENTER, fmt)
    ws[f"K{r}"].border = BOX

ws.conditional_formatting.add("J9", FormulaRule(formula=["$J$9>0"], fill=fill(RED), font=Font(color="9C0006", bold=True)))
ws.conditional_formatting.add("J9", FormulaRule(formula=["$J$9=0"], fill=fill(GREEN), font=Font(color="006100", bold=True)))
# Legend
ws.merge_cells("M4:U4"); ws["M4"] = "🎨 COLOR LEGEND"; style(ws["M4"], BLUE, font(11, True, "FFFFFF"))
for c in range(14, 22): ws.cell(4, c).fill = fill(BLUE); ws.cell(4, c).border = BOX
legend = [
    (F_IN, "✏ Input — กรอกเอง (ขอบทอง)", F_CALC, "Formula (สูตรอัตโนมัติ)", None),
    (GREEN, "Target Hit / ≥95% / Improved", RED, "Worse / <80%", None),
    (LGREEN, "Accuracy 90–94.99%", LYEL, "Accuracy 80–89.99%", None),
    (GOLD, "Rank 1 (Gold)", SILVER, "Rank 2 (Silver)", None),
    (BRONZE, "Rank 3 (Bronze)", "F2F2F2", "Inactive row (> Number of Teams)", None),
]
for i, (c1, t1, c2, t2, _) in enumerate(legend):
    r = 5 + i
    ws.cell(r, 13).fill = fill(c1); ws.cell(r, 13).border = BOX
    ws.merge_cells(start_row=r, start_column=14, end_row=r, end_column=16)
    ws.cell(r, 14, t1).font = font(9); ws.cell(r, 14).alignment = LEFT
    ws.cell(r, 17).fill = fill(c2); ws.cell(r, 17).border = BOX
    ws.merge_cells(start_row=r, start_column=18, end_row=r, end_column=21)
    ws.cell(r, 18, t2).font = font(9); ws.cell(r, 18).alignment = LEFT

# ---------- column map ----------
B_D = ["C", "E", "G", "I", "K"]; B_A = ["D", "F", "H", "J", "L"]
A_D = ["V", "X", "Z", "AB", "AD"]; A_A = ["W", "Y", "AA", "AC", "AE"]
headers = {"A": "Team", "B": "Target Distance (m)"}
for i in range(5):
    headers[B_D[i]] = f"Before Test {i+1}\nDistance (m)"; headers[B_A[i]] = f"Before Test {i+1}\nAccuracy"
    headers[A_D[i]] = f"After Test {i+1}\nDistance (m)"; headers[A_A[i]] = f"After Test {i+1}\nAccuracy"
summ = ["Avg Distance (m)", "Avg Accuracy", "Max (m)", "Min (m)", "Range (m)", "Std Dev (m)", "MAE (m)",
        "Target Hit Count", "Target Achievement %"]
for i, s in enumerate(summ):
    headers[L(CI("M") + i)] = "Before\n" + s
    headers[L(CI("AF") + i)] = "After\n" + s
headers.update({
    "AO": "Accuracy Improvement", "AP": "Range Reduction %", "AQ": "SD Reduction %", "AR": "MAE Reduction %",
    "AS": "Overall Improvement Score /30",
    "AT": "Shape\n/8", "AU": "Color\n/6", "AV": "Pattern\n/6", "AW": "AI Aesthetic Score /20",
    "AX": "AI Comment (paste from ChatGPT)",
    "AY": "Accuracy Score\n/30", "AZ": "Consistency Score\n/20", "BA": "Accuracy Improvement Score /15",
    "BB": "Variation Reduction Score /15", "BC": "AI Aesthetic Score\n/20", "BD": "TOTAL SCORE\n/100", "BE": "RANK",
    "BF": "Active", "BG": "k_Acc", "BH": "k_Range", "BI": "k_MAE", "BJ": "k_Aes", "BK": "k_Sort", "BL": "k_Close",
})
groups = [("A", "B", "TEAM", NAVY, "FFFFFF"),
          ("C", "L", "BEFORE IMPROVEMENT — 5 Test Rounds  (PLAN / DO)", BLUE, "FFFFFF"),
          ("M", "U", "BEFORE SUMMARY  (CHECK)", "5B9BD5", "FFFFFF"),
          ("V", "AE", "AFTER IMPROVEMENT — 5 Test Rounds  (ACT → DO)", NAVY, "FFFFFF"),
          ("AF", "AN", "AFTER SUMMARY  (CHECK)", "2F5597", "FFFFFF"),
          ("AO", "AS", "KAIZEN / IMPROVEMENT", YEL, NAVY),
          ("AT", "AX", "AI AESTHETIC — judged by ChatGPT", "8EA9DB", NAVY),
          ("AY", "BE", "SCORING  (Total 100)", NAVY, YEL),
          ("BF", "BL", "helper (hidden)", "808080", "FFFFFF")]
HR = R0 - 1; GR = R0 - 2
INPUTS = {"A", "B", "AT", "AU", "AV", "AX"} | set(B_D) | set(A_D)
for a, b, t, bg, fc in groups:
    ws.merge_cells(f"{a}{GR}:{b}{GR}"); ws[f"{a}{GR}"] = t
    for c in range(CI(a), CI(b) + 1):
        ws.cell(GR, c).fill = fill(bg); ws.cell(GR, c).border = BOX
    ws[f"{a}{GR}"].font = font(11, True, fc); ws[f"{a}{GR}"].alignment = CENTER
    for c in range(CI(a), CI(b) + 1):
        if L(c) in INPUTS:
            h = ws.cell(HR, c, "✏ กรอก\n" + headers[L(c)])
            style(h, IN_HDR, font(9, True, "FFFFFF"))
        else:
            h = ws.cell(HR, c, headers[L(c)])
            style(h, bg, font(9, True, fc))
ws.row_dimensions[GR].height = 24; ws.row_dimensions[HR].height = 64

notes = {
    "D": "Accuracy = MAX(0, 1 − |Actual − Target| / Target)",
    "R": "Sample standard deviation (STDEV.S) of the 5 distances; needs ≥2 tests",
    "S": "MAE = average of |Actual − Target|",
    "T": "Count of tests within Target ± Tolerance",
    "AO": "After Avg Accuracy − Before Avg Accuracy (percentage points)",
    "AP": "(Before Range − After Range) / Before Range. If Before = 0: 0% when After = 0, −100% when After > 0",
    "AS": "Accuracy Improvement Score + Variation Reduction Score (max 30)",
    "AY": "After Avg Accuracy × 30",
    "AZ": "MAX(0, 20 × (1 − After Range / Target)), capped 0–20",
    "BA": "15 × share of the accuracy gap closed: (After − Before) / (1 − Before), capped 0–15",
    "BB": "Range Reduction % × 15, capped 0–15 (15 if Before and After range are both 0)",
    "BE": "Tie-break: higher After Avg Accuracy → lower After Range → lower After MAE → higher Aesthetic",
}
for col, n in notes.items():
    ws[f"{col}{HR}"].comment = Comment(n, "Kaizen")

# ---------- formulas ----------
def lst(cols, r): return ",".join(f"{c}{r}" for c in cols)

def summary(r, D, A, start, rounds):
    c = [L(CI(start) + i) for i in range(9)]
    dl, al = lst(D, r), lst(A, r)
    act = f'$BF{r}<>1'
    absum = "+".join(f"IF(ISNUMBER({d}{r}),ABS({d}{r}-$B{r}),0)" for d in D)
    hits = "+".join(f"IF(ISNUMBER({d}{r}),(ABS({d}{r}-$B{r})<=Tolerance+0.000001)*1,0)" for d in D)
    return {
        c[0]: f'=IF(OR({act},COUNT({dl})=0),"",AVERAGE({dl}))',
        c[1]: f'=IF(OR({act},COUNT({al})=0),"",AVERAGE({al}))',
        c[2]: f'=IF(OR({act},COUNT({dl})=0),"",MAX({dl}))',
        c[3]: f'=IF(OR({act},COUNT({dl})=0),"",MIN({dl}))',
        c[4]: f'=IF(OR({act},COUNT({dl})=0),"",MAX({dl})-MIN({dl}))',
        c[5]: f'=IF(OR({act},COUNT({dl})<2),"",_xlfn.STDEV.S({dl}))',
        c[6]: f'=IF(OR({act},COUNT({dl})=0,N($B{r})<=0),"",({absum})/COUNT({dl}))',
        c[7]: f'=IF(OR({act},COUNT({dl})=0,N($B{r})<=0),"",{hits})',
        c[8]: f'=IF({c[7]}{r}="","",{c[7]}{r}/{rounds})',
    }

def reduction(b, a, r):
    return f'=IF(OR({b}{r}="",{a}{r}=""),"",IF({b}{r}=0,IF({a}{r}=0,0,-1),({b}{r}-{a}{r})/{b}{r}))'

FMT = {"dist": "0.00", "acc": "0.00%", "sd": "0.000", "int": "0", "pct": "0%",
       "imp": '+0.00%;[Red]-0.00%;0.00%', "score": "0.00"}
colfmt = {"A": "@", "B": "0.00"}
for i in range(5):
    colfmt[B_D[i]] = colfmt[A_D[i]] = FMT["dist"]; colfmt[B_A[i]] = colfmt[A_A[i]] = FMT["acc"]
for start in ("M", "AF"):
    for i, f in enumerate(["dist", "acc", "dist", "dist", "dist", "sd", "sd", "int", "pct"]):
        colfmt[L(CI(start) + i)] = FMT[f]
for c in ("AO", "AP", "AQ", "AR"): colfmt[c] = FMT["imp"]
for c in ("AS", "AT", "AU", "AV", "AW", "AY", "AZ", "BA", "BB", "BC", "BD"): colfmt[c] = "0.0" if c in ("AT", "AU", "AV") else FMT["score"]
colfmt["AX"] = "@"; colfmt["BE"] = "0"

LASTCOL = CI("BL")

for r in range(R0, R1 + 1):
    k = r - (R0 - 1)
    F = {}
    F["BF"] = f"=IF(ROW()-{R0-1}<=NumTeams,1,0)"
    F["A"] = f'=IF($BF{r}=1,"Team "&TEXT(ROW()-{R0-1},"00"),"")'
    for D, A in ((B_D, B_A), (A_D, A_A)):
        for d, a in zip(D, A):
            F[a] = f'=IF(OR($BF{r}<>1,NOT(ISNUMBER({d}{r})),N($B{r})<=0),"",MAX(0,1-ABS({d}{r}-$B{r})/$B{r}))'
    F.update(summary(r, B_D, B_A, "M", "BeforeRounds"))
    F.update(summary(r, A_D, A_A, "AF", "AfterRounds"))
    F["AO"] = f'=IF(OR(N{r}="",AG{r}=""),"",AG{r}-N{r})'
    F["AP"] = reduction("Q", "AJ", r)
    F["AQ"] = reduction("R", "AK", r)
    F["AR"] = reduction("S", "AL", r)
    F["AS"] = f'=IF(AND(BA{r}="",BB{r}=""),"",N(BA{r})+N(BB{r}))'
    F["AW"] = f'=IF(OR($BF{r}<>1,COUNT(AT{r}:AV{r})=0),"",MIN(20,SUM(AT{r}:AV{r})))'
    F["AY"] = f'=IF(OR($BF{r}<>1,AG{r}=""),"",MIN(30,MAX(0,AG{r}*30)))'
    F["AZ"] = f'=IF(OR($BF{r}<>1,AJ{r}="",N($B{r})<=0),"",MIN(20,MAX(0,20*(1-AJ{r}/$B{r}))))'
    F["BA"] = f'=IF(AO{r}="","",IF(N{r}>=1,IF(AG{r}>=N{r},15,0),MIN(15,MAX(0,15*(AG{r}-N{r})/(1-N{r})))))'
    F["BB"] = f'=IF(AP{r}="","",IF(AND(Q{r}=0,AJ{r}=0),15,MIN(15,MAX(0,AP{r}*15))))'
    F["BC"] = f'=IF(AW{r}="","",AW{r})'
    F["BD"] = f'=IF(OR($BF{r}<>1,AG{r}=""),"",ROUND(MIN(100,SUM(AY{r}:BC{r})),2))'
    F["BG"] = f'=IF(BD{r}="","",ROUND(N(AG{r}),6))'
    F["BH"] = f'=IF(BD{r}="","",ROUND(N(AJ{r}),4))'
    F["BI"] = f'=IF(BD{r}="","",ROUND(N(AL{r}),4))'
    F["BJ"] = f'=IF(BD{r}="","",ROUND(N(AW{r}),2))'
    rg = lambda c: f"{c}${R0}:{c}${R1}"
    T, Ac, Ra, Ma, Ae = rg("BD"), rg("BG"), rg("BH"), rg("BI"), rg("BJ")
    F["BE"] = (f'=IF(BD{r}="","",1+COUNTIFS({T},">"&BD{r})'
               f'+COUNTIFS({T},BD{r},{Ac},">"&BG{r})'
               f'+COUNTIFS({T},BD{r},{Ac},BG{r},{Ra},"<"&BH{r})'
               f'+COUNTIFS({T},BD{r},{Ac},BG{r},{Ra},BH{r},{Ma},"<"&BI{r})'
               f'+COUNTIFS({T},BD{r},{Ac},BG{r},{Ra},BH{r},{Ma},BI{r},{Ae},">"&BJ{r}))')
    F["BK"] = f'=IF(BE{r}="","",BE{r}*100+ROW()-{R0-1})'
    F["BL"] = f'=IF(OR(AF{r}="",N($B{r})<=0),"",ABS(AF{r}-$B{r}))'

    for ci in range(1, LASTCOL + 1):
        col = L(ci); c = ws.cell(r, ci)
        if col in F: c.value = F[col]
        is_in = col in INPUTS
        bold = col in ("A", "BD", "BE", "AW", "AG", "N")
        style(c, F_IN if is_in else F_CALC,
              font(11 if is_in else 10, bold or is_in, "0000FF" if is_in else "404040"),
              LEFT if col in ("A", "AX") else CENTER, colfmt.get(col, "General"))
        if is_in: c.protection = UNLOCK; c.border = IN_BOX
    ws.row_dimensions[r].height = 26

# demo / example data
if DEMO:
    random.seed(7)
    targets = [15, 15, 12, 18, 15, 14, 16, 15, 13, 17]
    comments = [
        "รูปทรงสมมาตร สีเข้ากันดี ลวดลายโดดเด่น แต่ปีกซ้ายขวายังไม่เท่ากันเล็กน้อย",
        "สีสันสดใส ลวดลายมีเอกลักษณ์ การพับเรียบร้อย สัดส่วนลำตัวยาวไปเล็กน้อย",
        "รูปทรงเรียบง่าย สะอาดตา แต่สีและลวดลายยังไม่โดดเด่น",
        "ลวดลายสร้างสรรค์มาก โทนสีน้ำเงิน-เหลืองสวยงาม ปีกพับคมชัด",
        "รูปทรงสมดุลดี แต่สีหลายโทนเกินไปทำให้ดูรก",
        "การพับประณีต สมมาตรดีมาก ลวดลายเรียบแต่เข้ากับรูปทรง",
        "สีโดดเด่น แต่ปลายจมูกจรวดยับเล็กน้อย",
        "ดีไซน์มีธีมชัดเจน ลวดลายสอดคล้องกับรูปทรง สวยงามโดยรวม",
        "รูปทรงยังไม่สมมาตร ปีกขวาใหญ่กว่า สีเรียบร้อยดี",
        "ลวดลายละเอียด สีกลมกลืน รูปทรงสมดุล",
    ]
    for i in range(10):
        r = R0 + i; t = targets[i]
        ws[f"B{r}"] = t
        bsd, bbias = random.uniform(1.0, 2.6), random.uniform(-3, 2)
        asd, abias = random.uniform(0.15, 0.8), random.uniform(-0.6, 0.4)
        for d in B_D: ws[f"{d}{r}"] = round(max(3, random.gauss(t + bbias, bsd)), 1)
        for d in A_D: ws[f"{d}{r}"] = round(max(3, random.gauss(t + abias, asd)), 1)
        ws[f"AT{r}"] = random.choice([5, 5.5, 6, 6.5, 7, 7.5, 8])
        ws[f"AU{r}"] = random.choice([3.5, 4, 4.5, 5, 5.5, 6])
        ws[f"AV{r}"] = random.choice([3, 3.5, 4, 4.5, 5, 5.5, 6])
        ws[f"AX{r}"] = comments[i]
    ws["A12"] = "Rocket Rangers"; ws["A13"] = "Lean Eagles"; ws["A14"] = "Kaizen Jets"

# data validation for inputs
def dv_add(sqref, lo, hi, title, msg):
    v = DataValidation(type="decimal", operator="between", formula1=str(lo), formula2=str(hi),
                       showErrorMessage=True, errorTitle=title, error=msg,
                       showInputMessage=True, promptTitle=title, prompt=msg)
    ws.add_data_validation(v)
    for part in sqref.split(): v.add(part)
dv_add(f"B{R0}:B{R1}", 0.1, 100, "Target Distance", "กรอก Target ของทีมนี้ (0.1–100 m) — แต่ละทีมไม่เท่ากันได้")
dv_add(" ".join(f"{c}{R0}:{c}{R1}" for c in B_D + A_D), 0, 100, "Distance", "Measured distance 0–100 m (decimals OK)")
dv_add(f"AT{R0}:AT{R1}", 0, 8, "Shape", "Shape score 0–8 (decimals OK, e.g. 7.5)")
dv_add(f"AU{R0}:AU{R1}", 0, 6, "Color", "Color score 0–6 (decimals OK, e.g. 5.5)")
dv_add(f"AV{R0}:AV{R1}", 0, 6, "Pattern", "Pattern score 0–6 (decimals OK)")

# conditional formatting
ALL = f"A{R0}:BE{R1}"
def cf(rng, formula, bg, fc=None, bold=False, stop=False, border=None):
    ws.conditional_formatting.add(rng, FormulaRule(formula=[formula], fill=fill(bg),
        font=Font(color=fc, bold=bold) if (fc or bold) else None, border=border, stopIfTrue=stop))
cf(ALL, f"$BF{R0}<>1", "F2F2F2", "BFBFBF", stop=True, border=BOX)
cf(f"A{R0}:B{R1}", f'AND($BF{R0}=1,OR(A{R0}="",AND(COLUMN(A{R0})=2,N(A{R0})<=0)))', RED, "9C0006", True)
for d in B_D + A_D:
    cf(f"{d}{R0}:{d}{R1}", f"AND(ISNUMBER({d}{R0}),N($B{R0})>0,ABS({d}{R0}-$B{R0})<=Tolerance+0.000001)", GREEN, "006100", True)
acc_after = A_A + ["AG"]
for c in acc_after:
    rng = f"{c}{R0}:{c}{R1}"; x = f"{c}{R0}"
    cf(rng, f"AND(ISNUMBER({x}),{x}>=0.95)", GREEN, "006100", True)
    cf(rng, f"AND(ISNUMBER({x}),{x}>=0.9,{x}<0.95)", LGREEN, "375623")
    cf(rng, f"AND(ISNUMBER({x}),{x}>=0.8,{x}<0.9)", LYEL, "7F6000")
    cf(rng, f"AND(ISNUMBER({x}),{x}<0.8)", RED, "9C0006")
for c in ("AO", "AP", "AQ", "AR"):
    rng = f"{c}{R0}:{c}{R1}"; x = f"{c}{R0}"
    cf(rng, f"AND(ISNUMBER({x}),{x}>0)", GREEN, "006100", True)
    cf(rng, f"AND(ISNUMBER({x}),{x}<0)", RED, "9C0006", True)
cf(f"AS{R0}:AS{R1}", f"AND(ISNUMBER(AS{R0}),AS{R0}>0)", GREEN, "006100", True)
for rk, col in ((1, GOLD), (2, SILVER), (3, BRONZE)):
    cf(f"BE{R0}:BE{R1}", f"$BE{R0}={rk}", col, "000000", True)
    cf(f"A{R0}:A{R1}", f"$BE{R0}={rk}", col, "000000", True)
    cf(f"BD{R0}:BD{R1}", f"$BE{R0}={rk}", col, "000000", True)

# widths
widths = {"A": 18, "B": 10, "AX": 46, "BE": 8, "BD": 11}
for ci in range(1, LASTCOL + 1):
    col = L(ci)
    ws.column_dimensions[col].width = widths.get(col, 10.5)
for col in ("BF", "BG", "BH", "BI", "BJ", "BK", "BL"):
    ws.column_dimensions[col].hidden = True
ws.freeze_panes = f"C{R0}"
ws.auto_filter.ref = f"A{HR}:BE{R1}"
ws.protection.sheet = True
ws.protection.autoFilter = False
ws.protection.sort = False
ws.protection.formatColumns = False
ws.protection.formatRows = False
ws.page_setup.orientation = "landscape"; ws.page_setup.fitToWidth = 1; ws.page_setup.fitToHeight = 0
ws.sheet_properties.pageSetUpPr.fitToPage = True
ws.print_title_rows = f"{GR}:{HR}"

# =====================================================================
# SCOREBOARD
# =====================================================================
s = wsS; s.sheet_view.showGridLines = False; s.sheet_view.zoomScale = 100
s.merge_cells("A1:J1"); s["A1"] = "🏆 Paper Rocket Kaizen Challenge — SCOREBOARD"
s["A1"].font = font(20, True, "FFFFFF"); s["A1"].fill = fill(NAVY); s["A1"].alignment = CENTER
s.merge_cells("A2:J2"); s["A2"] = "Plan → Do → Check → Act   |   Sorted by Total Score (tie-break: After Accuracy ▸ After Range ▸ After MAE ▸ Aesthetic)"
s["A2"].font = font(11, True, NAVY); s["A2"].fill = fill(YEL); s["A2"].alignment = CENTER
s.row_dimensions[1].height = 40; s.row_dimensions[2].height = 22
SH = ["Rank", "Team", "Target (m)", "Before Accuracy", "After Accuracy", "Before Range (m)", "After Range (m)",
      "Accuracy Improvement", "Aesthetic Score /20", "TOTAL SCORE /100"]
SRC = [("BE", "0"), ("A", "@"), ("B", "0.00"), ("N", "0.00%"), ("AG", "0.00%"), ("Q", "0.00"), ("AJ", "0.00"),
       ("AO", FMT["imp"]), ("AW", "0.0"), ("BD", "0.00")]
for i, h in enumerate(SH):
    style(s.cell(4, i + 1, h), NAVY, font(11, True, "FFFFFF"))
style(s.cell(4, 11, "row"), "808080", font(9, True, "FFFFFF"))
s.row_dimensions[4].height = 36
key = f"{TS}!$BK${R0}:$BK${R1}"
for k in range(1, MAXT + 1):
    r = 4 + k
    s.cell(r, 11, f'=IF({k}>COUNT({key}),"",MATCH(SMALL({key},{k}),{key},0))')
    style(s.cell(r, 11), F_CALC, font(9))
    for i, (col, fmt) in enumerate(SRC):
        c = s.cell(r, i + 1, f'=IF($K{r}="","",INDEX({TS}!${col}${R0}:${col}${R1},$K{r}))')
        style(c, None, font(14 if i in (0, 9) else 12, i in (0, 1, 9)),
              LEFT if i == 1 else CENTER, fmt, border=False)
    s.row_dimensions[r].height = 24
for rk, col in ((1, GOLD), (2, SILVER), (3, BRONZE)):
    s.conditional_formatting.add(f"A5:J{4+MAXT}", FormulaRule(formula=[f"$A5={rk}"], fill=fill(col),
                                 font=Font(bold=True, color="000000"), border=BOX, stopIfTrue=True))
s.conditional_formatting.add(f"A5:J{4+MAXT}", FormulaRule(formula=['AND($K5<>"",ISODD(ROW()))'], fill=fill(F_CALC), border=BOX))
s.conditional_formatting.add(f"A5:J{4+MAXT}", FormulaRule(formula=['AND($K5<>"",ISEVEN(ROW()))'], fill=fill("EEF4FB"), border=BOX))
s.conditional_formatting.add(f"H5:H{4+MAXT}", FormulaRule(formula=["AND(ISNUMBER(H5),H5>0)"], font=Font(color="006100", bold=True)))
s.conditional_formatting.add(f"H5:H{4+MAXT}", FormulaRule(formula=["AND(ISNUMBER(H5),H5<0)"], font=Font(color="9C0006", bold=True)))
for col, w in zip("ABCDEFGHIJK", [9, 24, 12, 15, 15, 15, 15, 16, 15, 17, 6]):
    s.column_dimensions[col].width = w
s.column_dimensions["K"].hidden = True
s.freeze_panes = "A5"
s.protection.sheet = True; s.protection.formatColumns = False; s.protection.formatRows = False
s.page_setup.orientation = "landscape"; s.sheet_properties.pageSetUpPr.fitToPage = True
s.page_setup.fitToWidth = 1; s.page_setup.fitToHeight = 0

# =====================================================================
# CHART DATA (hidden) + dynamic names
# =====================================================================
c = wsC
cols = [("Team", "A", "@"), ("Before Avg Accuracy", "N", "0.00%"), ("After Avg Accuracy", "AG", "0.00%"),
        ("Total Score", "BD", "0.00"), ("Before Range (m)", "Q", "0.00"), ("After Range (m)", "AJ", "0.00")]
for j, (h, src, fmt) in enumerate(cols):
    c.cell(1, j + 1, h).font = font(10, True)
    for k in range(1, MAXT + 1):
        r = k + 1
        if src == "A":
            f = f'=IF(ROW()-1>NumTeams,"",INDEX({TS}!$A${R0}:$A${R1},ROW()-1)&"")'
        else:
            f = f'=IF(ROW()-1>NumTeams,"",N(INDEX({TS}!${src}${R0}:${src}${R1},ROW()-1)))'
        cc = c.cell(r, j + 1, f); cc.number_format = fmt; cc.font = font()
    c.column_dimensions[L(j + 1)].width = 20
names = {}
for j, (h, src, fmt) in enumerate(cols):
    nm = ["cdTeam", "cdBeforeAcc", "cdAfterAcc", "cdTotal", "cdBeforeRange", "cdAfterRange"][j]
    col = L(j + 1)
    c.defined_names[nm] = DefinedName(nm, attr_text=f"OFFSET(ChartData!${col}$2,0,0,MAX(1,NumTeams),1)")
    names[nm] = col
c.sheet_state = "hidden"

# =====================================================================
# DASHBOARD
# =====================================================================
d = wsD; d.sheet_view.showGridLines = False; d.sheet_view.zoomScale = 75
from openpyxl.styles import GradientFill
BG, BG2, PUR, RIB = "1B1F5E", "262C7A", "5B3FC4", "E03A3E"
def grad(a, b, deg=90): return GradientFill(type="linear", degree=deg, stop=(a, b))
LASTD = 20  # column T
TROWS = MAXT
T0 = 19                      # table first data row
TEND = T0 + TROWS - 1
CH0 = TEND + 3               # charts start row
for ci in range(1, LASTD + 1):
    for r in range(1, CH0 + 40):
        d.cell(r, ci).fill = fill(BG)
widths = {"A": 2, "B": 11, "C": 11, "D": 11, "E": 2, "F": 8, "G": 17, "S": 11, "T": 2}
for ci in range(1, LASTD + 1):
    d.column_dimensions[L(ci)].width = widths.get(L(ci), 10.5)

# ---- header ----
d.merge_cells("B1:D1"); d["B1"] = "CHANGAN"; d["B1"].font = font(16, True, "FFFFFF"); d["B1"].alignment = LEFT
d.merge_cells("I1:Q1"); d["I1"] = "สรุปผลการแข่งขัน"
d["I1"].font = font(16, True, "FFFFFF"); d["I1"].alignment = CENTER
for ci in range(CI("I"), CI("Q") + 1): d.cell(1, ci).fill = grad("C00000", RIB)
d.merge_cells("F2:S3"); d["F2"] = "🚀 Paper Rocket Kaizen Challenge"
d["F2"].font = Font(name=FONT, size=32, bold=True, color="FFD966"); d["F2"].alignment = CENTER
for r in (2, 3):
    for ci in range(CI("F"), CI("S") + 1): d.cell(r, ci).fill = grad("3A2C9A", BG, 90)
d.merge_cells("F4:S4"); d["F4"] = "Plan → Do → Check → Act   |   CPS · Lean Kaizen Training"
d["F4"].font = font(12, True, "FFFFFF", True); d["F4"].alignment = CENTER
d.row_dimensions[1].height = 26; d.row_dimensions[2].height = 40; d.row_dimensions[3].height = 40
d.row_dimensions[4].height = 20; d.row_dimensions[5].height = 10

def rng(col): return f"{TS}!${col}${R0}:${col}${R1}"
def team_of(stat, col):
    return f'=IF(COUNT({rng(col)})=0,"",INDEX({rng("A")},MATCH({stat}({rng(col)}),{rng(col)},0)))'

# ---- podium (Top 3) ----
SB = lambda c, k: f"Scoreboard!${c}${4+k}"
podium = [  # (rank, cols, top row, medal, ribbon colour, score gradient, base colour)
    (2, ("G", "J"), 12, "🥈  อันดับ 2", "2E5AAC", ("FFFFFF", "BFBFBF"), "A6A6A6"),
    (1, ("K", "O"), 10, "👑🥇  อันดับ 1", RIB, ("FFF2CC", "FFC000"), "BF9000"),
    (3, ("P", "S"), 12, "🥉  อันดับ 3", "A0522D", ("FBE5D6", "F4B183"), "C55A11"),
]
for rk, (a, b), top, medal, rib, sg, base in podium:
    def band(r, val, fnt, fl, fmt=None):
        d.merge_cells(f"{a}{r}:{b}{r}"); c = d[f"{a}{r}"]; c.value = val; c.font = fnt; c.alignment = CENTER
        if fmt: c.number_format = fmt
        for ci in range(CI(a), CI(b) + 1): d.cell(r, ci).fill = fl
    band(top, medal, font(14, True, "FFD966"), fill(BG))
    band(top + 1, f'=IF({SB("B", rk)}="","—",{SB("B", rk)})', font(16, True, "FFFFFF"), fill(rib))
    d.merge_cells(f"{a}{top+2}:{b}{16}")
    c = d[f"{a}{top+2}"]; c.value = f'=IF({SB("J", rk)}="","—",{SB("J", rk)})'
    c.font = Font(name=FONT, size=44 if rk == 1 else 36, bold=True, color="7B1C1C" if rk == 1 else "1F1F5F")
    c.alignment = CENTER; c.number_format = "0.0"
    for r in range(top + 2, 17):
        for ci in range(CI(a), CI(b) + 1): d.cell(r, ci).fill = grad(sg[0], sg[1])
    band(17, "", font(), fill(base))
for r, h in zip(range(6, 18), [30, 30, 30, 30, 26, 26, 26, 28, 34, 34, 34, 10]): d.row_dimensions[r].height = h


# ---- CHANGAN cartoon images (cropped from the organiser's poster design) ----
import os
from openpyxl.drawing.image import Image as XLImage
from openpyxl.drawing.spreadsheet_drawing import OneCellAnchor, AnchorMarker
from openpyxl.drawing.xdr import XDRPositiveSize2D
ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
EMU = 9525
def colpx(col): return int(d.column_dimensions[col].width * 7 + 5)
def place(fn, col, row, size, x_off=0, y_off=0):
    img = XLImage(os.path.join(ASSETS, fn)); img.width = img.height = size
    img.anchor = OneCellAnchor(_from=AnchorMarker(col=CI(col) - 1, colOff=x_off * EMU, row=row - 1, rowOff=y_off * EMU),
                               ext=XDRPositiveSize2D(size * EMU, size * EMU))
    d.add_image(img)
for rk, (a, b), top, *_ in podium:
    span = sum(colpx(L(ci)) for ci in range(CI(a), CI(b) + 1))
    sz = 118 if rk == 1 else 104
    place(f"avatar_{rk}.png", a, top - 4, sz, (span - sz) // 2, 2)
place("mascot_left.png", "F", 1, 122, 4, 2)
place("mascot_right.png", "R", 1, 122, colpx("R") + colpx("S") - 126, 2)

# ---- left KPI cards ----
cards = [
    ("🎯 เป้าหมายระยะบิน (แต่ละทีม)",
     f'=IF(COUNTIFS({rng("BF")},1,{rng("B")},">0")=0,"-",IF(_xlfn.MINIFS({rng("B")},{rng("BF")},1)=_xlfn.MAXIFS({rng("B")},{rng("BF")},1),TEXT(_xlfn.MINIFS({rng("B")},{rng("BF")},1),"0.0")&" เมตร",TEXT(_xlfn.MINIFS({rng("B")},{rng("BF")},1),"0.0")&" – "&TEXT(_xlfn.MAXIFS({rng("B")},{rng("BF")},1),"0.0")&" m"))',
     "@", f'=IF(COUNTIFS({rng("BF")},1,{rng("B")},">0")=0,"Tolerance ± "&TEXT(Tolerance,"0.0")&" m","เฉลี่ย "&TEXT(AVERAGEIFS({rng("B")},{rng("BF")},1,{rng("B")},">0"),"0.0")&" m · Tolerance ± "&TEXT(Tolerance,"0.0")&" m")', "C00000"),
    ("✈ ระยะเฉลี่ยที่ดีที่สุด (หลังปรับปรุง)",
     f'=IF(COUNT({rng("BL")})=0,"-",INDEX({rng("AF")},MATCH(MIN({rng("BL")}),{rng("BL")},0)))', '0.0" เมตร"',
     team_of("MIN", "BL"), "C00000"),
    ("📈 การปรับปรุงสูงสุด", f'=IF(COUNT({rng("AO")})=0,"-",MAX({rng("AO")}))', '+0.0%;-0.0%;0.0%',
     team_of("MAX", "AO"), "00A651"),
    ("🎯 ความแม่นยำสูงสุด", f'=IF(COUNT({rng("AG")})=0,"-",MAX({rng("AG")}))', "0.0%", team_of("MAX", "AG"), "C00000"),
    ("👥 จำนวนทีม", "=NumTeams", '0" ทีม"', '="จัดอันดับแล้ว "&COUNT(' + rng("BE") + ')&" ทีม"', "1F3864"),
    ("📊 Accuracy เฉลี่ย (ก่อน)", f'=IF(COUNT({rng("N")})=0,"-",AVERAGE({rng("N")}))', "0.0%", '="Before Improvement"', "1F3864"),
    ("📊 Accuracy เฉลี่ย (หลัง)", f'=IF(COUNT({rng("AG")})=0,"-",AVERAGE({rng("AG")}))', "0.0%", '="After Improvement"', "1F3864"),
    ("📈 การปรับปรุงเฉลี่ย", f'=IF(COUNT({rng("AO")})=0,"-",AVERAGE({rng("AO")}))', '+0.0%;-0.0%;0.0%',
     '="Accuracy ที่เพิ่มขึ้นเฉลี่ย"', "00A651"),
    ("📏 After Range ต่ำสุด", f'=IF(COUNT({rng("AJ")})=0,"-",MIN({rng("AJ")}))', '0.00" m"', team_of("MIN", "AJ"), "1F3864"),
]
r = 6
card_border = Border(left=Side("medium", "8EA9DB"), right=Side("medium", "8EA9DB"))
for lab, f, fmt, sub, vc in cards:
    for rr, val, fnt, fl, h in ((r, lab, font(10, True, "FFFFFF"), grad("2E75B6", "4A3FC4", 0), 22),
                                (r + 1, f, Font(name=FONT, size=22, bold=True, color=vc), fill("FFFFFF"), 34),
                                (r + 2, sub, font(9, True, "595959", True), fill("FFF9E6"), 18)):
        d.merge_cells(f"B{rr}:D{rr}"); c = d[f"B{rr}"]; c.value = val; c.font = fnt; c.alignment = CENTER
        if rr == r + 1: c.number_format = fmt
        for ci in (2, 3, 4): d.cell(rr, ci).fill = fl
        if d.row_dimensions[rr].height is None or d.row_dimensions[rr].height < h: d.row_dimensions[rr].height = h
    r += 4

# ---- ranking table ----
TH = ["อันดับ", "Team", "เป้าหมาย\n(m)", "ระยะเฉลี่ย\n(ก่อนปรับปรุง)", "ระยะเฉลี่ย\n(หลังปรับปรุง)", "ผลปรับปรุง\n(Accuracy)",
      "ความแม่นยำ\n/30", "ความสม่ำเสมอ\n/20", "ปรับปรุง Acc.\n/15", "ลดการแกว่ง\n/15",
      "รูปทรง\n/8", "สีสัน\n/6", "ลวดลาย\n/6", "ผลรวม\n/100"]
TSRC = [("BE", "0"), ("A", "@"), ("B", "0.0"), ("M", "0.0"), ("AF", "0.0"), ("AO", '[Color10]+0.0%;[Red]-0.0%;0.0%'), ("AY", "0.0"),
        ("AZ", "0.0"), ("BA", "0.0"), ("BB", "0.0"), ("AT", "0.0"), ("AU", "0.0"), ("AV", "0.0"), ("BD", "0.0")]
for i, h in enumerate(TH):
    c = d.cell(T0 - 1, CI("F") + i, h); c.font = font(10, True, "FFFFFF"); c.alignment = CENTER
    c.fill = grad("6A4FD8", "4B32B0"); c.border = Border(left=Side("thin", "8C7AE6"), right=Side("thin", "8C7AE6"))
d.row_dimensions[T0 - 1].height = 40
for k in range(1, TROWS + 1):
    rr = T0 + k - 1
    for i, (col, fmt) in enumerate(TSRC):
        c = d.cell(rr, CI("F") + i,
                   f'=IF(Scoreboard!$K${4+k}="","",INDEX({TS}!${col}${R0}:${col}${R1},Scoreboard!$K${4+k}))')
        c.number_format = fmt; c.alignment = CENTER
        c.font = Font(name=FONT, size=13 if i in (0, 13) else 11, bold=i in (0, 1, 5, 13))
    d.row_dimensions[rr].height = 22
TR = f"F{T0}:S{TEND}"
rowb = Border(bottom=Side("thin", "D9D9D9"), left=Side("thin", "E7E6F7"), right=Side("thin", "E7E6F7"))
def dcf(rng_, formula, bg=None, fc=None, bold=False, border=None, stop=False):
    d.conditional_formatting.add(rng_, FormulaRule(formula=[formula], fill=fill(bg) if bg else None,
        font=Font(color=fc, bold=bold) if (fc or bold) else None, border=border, stopIfTrue=stop))
dcf(f"S{T0}:S{TEND}", f"$F{T0}=1", RIB, "FFFFFF", True, rowb, True)
dcf(f"S{T0}:S{TEND}", f"$F{T0}=2", "4B32B0", "FFFFFF", True, rowb, True)
dcf(f"S{T0}:S{TEND}", f"$F{T0}=3", "E46C0A", "FFFFFF", True, rowb, True)
for rk, col in ((1, "FFE699"), (2, "DDEBF7"), (3, "FBE5D6")):
    dcf(TR, f"$F{T0}={rk}", col, "000000", True, rowb, False)
dcf(TR, f'AND($F{T0}<>"",ISEVEN(ROW()))', "F3F1FD", None, False, rowb)
dcf(TR, f'$F{T0}<>""', "FFFFFF", None, False, rowb)
d.merge_cells(f"F{TEND+1}:S{TEND+1}")
d[f"F{TEND+1}"] = "เรียงตามคะแนนรวม  |  Tie-break: After Accuracy ▸ After Range ▸ After MAE ▸ Aesthetic"
d[f"F{TEND+1}"].font = font(9, False, "BFBFBF", True); d[f"F{TEND+1}"].alignment = CENTER

def finish(ch, title, ytitle, pct=False):
    ch.title = title; ch.roundedCorners = False; ch.style = 10
    ch.y_axis.title = ytitle; ch.x_axis.delete = False; ch.y_axis.delete = False
    ch.legend.position = "b"; ch.legend.overlay = False
    if pct: ch.y_axis.number_format = "0%"; ch.y_axis.scaling.min = 0; ch.y_axis.scaling.max = 1
    else: ch.y_axis.scaling.min = 0
    ch.width, ch.height = 16.5, 9

def dyn_chart(title, series, ytitle, pct=False, colors=None):
    ch = BarChart(); ch.type = "col"; ch.grouping = "clustered"; ch.gapWidth = 60
    for j, nm in enumerate(series):
        col = names[nm]
        ref = Reference(wsC, min_col=CI(col), min_row=1, max_row=MAXT + 1)
        ch.add_data(ref, titles_from_data=True)
    ch.set_categories(Reference(wsC, min_col=1, min_row=2, max_row=MAXT + 1))
    for j, (ser, nm) in enumerate(zip(ch.series, series)):
        ser.val.numRef.f = f"ChartData!{nm}"
        ser.cat.numRef = None
        ser.cat.strRef = StrRef(f="ChartData!cdTeam")
        if colors:
            ser.graphicalProperties.solidFill = colors[j]; ser.graphicalProperties.line.solidFill = colors[j]
    finish(ch, title, ytitle, pct)
    return ch

ch1 = dyn_chart("Chart 1: Before vs After Average Accuracy by Team", ["cdBeforeAcc", "cdAfterAcc"], "Accuracy", True, ["9DC3E6", NAVY])
ch2 = dyn_chart("Chart 2: Total Score by Team", ["cdTotal"], "Score /100", False, [BLUE])
ch2.y_axis.scaling.max = 100; ch2.legend = None
ch3 = dyn_chart("Chart 3: Before Range vs After Range (lower = more consistent)", ["cdBeforeRange", "cdAfterRange"], "Range (m)", False, ["F4B183", "548235"])

ch4 = BarChart(); ch4.type = "bar"; ch4.grouping = "clustered"; ch4.gapWidth = 40
ch4.add_data(Reference(wsS, min_col=10, min_row=4, max_row=9), titles_from_data=True)
ch4.set_categories(Reference(wsS, min_col=2, min_row=5, max_row=9))
ch4.series[0].graphicalProperties.solidFill = YEL; ch4.series[0].graphicalProperties.line.solidFill = "BF9000"
finish(ch4, "Chart 4: Top 5 Ranking (Total Score)", "Score /100")
ch4.y_axis.scaling.max = 100; ch4.x_axis.scaling.orientation = "maxMin"; ch4.legend = None
from openpyxl.chart.label import DataLabelList
ch4.dataLabels = DataLabelList(); ch4.dataLabels.showVal = True
for _c in (ch4, ch2):
    pass
ch2.dataLabels = DataLabelList(); ch2.dataLabels.showVal = True
for _c in (ch2, ch4):
    dl = _c.dataLabels; dl.showSerName = False; dl.showCatName = False; dl.showLegendKey = False; dl.showPercent = False
    dl.numFmt = "0.00"
ch4.y_axis.number_format = "0"; ch2.y_axis.number_format = "0"

d.merge_cells(f"B{CH0-1}:S{CH0-1}"); d[f"B{CH0-1}"] = "📊 กราฟวิเคราะห์ผล (Charts)"
d[f"B{CH0-1}"].font = font(14, True, "FFD966"); d[f"B{CH0-1}"].alignment = LEFT
d.add_chart(ch1, f"B{CH0}"); d.add_chart(ch2, f"K{CH0}"); d.add_chart(ch3, f"B{CH0+20}"); d.add_chart(ch4, f"K{CH0+20}")
d.print_area = f"A1:S{TEND+1}"
d.protection.sheet = True; d.protection.objects = False
d.page_setup.orientation = "landscape"; d.sheet_properties.pageSetUpPr.fitToPage = True

# =====================================================================
# INSTRUCTIONS
# =====================================================================
I = wsI; I.sheet_view.showGridLines = False
I.column_dimensions["A"].width = 2; I.column_dimensions["B"].width = 6
I.column_dimensions["C"].width = 34; I.column_dimensions["D"].width = 70; I.column_dimensions["E"].width = 22
I.merge_cells("B1:E1"); I["B1"] = "🚀 Paper Rocket Kaizen Challenge"
I["B1"].font = font(24, True, "FFFFFF"); I["B1"].alignment = LEFT
I.merge_cells("B2:E2"); I["B2"] = "Plan → Do → Check → Act   |   CHANGAN · CPS · Lean Kaizen Training"
I["B2"].font = font(13, True, NAVY); I["B2"].alignment = LEFT
for col in range(1, 6): I.cell(1, col).fill = fill(NAVY); I.cell(2, col).fill = fill(YEL)
I.row_dimensions[1].height = 44; I.row_dimensions[2].height = 24
row = [4]
def section(t):
    r = row[0]; I.merge_cells(f"B{r}:E{r}"); I[f"B{r}"] = t
    I[f"B{r}"].font = font(13, True, "FFFFFF"); I[f"B{r}"].alignment = LEFT
    for col in range(2, 6): I.cell(r, col).fill = fill(BLUE)
    I.row_dimensions[r].height = 24; row[0] += 1
def line(a, b, cc, e="", h=None, bg=None):
    r = row[0]
    for col, v in zip("BCDE", (a, b, cc, e)):
        x = I[f"{col}{r}"]; x.value = v; x.border = BOX
        x.font = font(10, col in "BC"); x.alignment = CENTER if col == "B" else LEFT
        if bg: x.fill = fill(bg)
    if h: I.row_dimensions[r].height = h
    row[0] += 1
def head(*vals):
    r = row[0]
    for col, v in zip("BCDE", vals):
        x = I[f"{col}{r}"]; x.value = v; style(x, "D6DCE4", font(10, True), CENTER)
    row[0] += 1

section("1. ขั้นตอนกิจกรรม (Activity Steps)")
head("#", "Step", "รายละเอียด / What to do", "PDCA")
steps = [
    ("กำหนด Target Distance", "แต่ละทีมกำหนดระยะเป้าหมายเอง (ไม่จำเป็นต้องเท่ากัน) เช่น 15.0 m → กรอกใน Team Score คอลัมน์ B", "PLAN"),
    ("ออกแบบ Paper Rocket", "ออกแบบรูปทรง ปีก น้ำหนัก และลวดลาย ตามแนวคิดของทีม", "PLAN"),
    ("Test Before 5 ครั้ง", "ยิง/ปล่อยจรวด 5 รอบ ด้วยวิธีเดียวกันทุกครั้ง (มาตรฐานการทดสอบ)", "DO"),
    ("บันทึก Distance", "กรอกระยะจริงใน Before Test 1–5 Distance (ช่องสีเหลือง) ระบบคำนวณ Accuracy ให้อัตโนมัติ", "DO"),
    ("วิเคราะห์ Accuracy และ Variation", "ดู Before Avg Accuracy, Range, SD, MAE และ Target Hit", "CHECK"),
    ("หา Problem / Cause", "ใช้ 5 Why / Fishbone หาสาเหตุที่ระยะไม่ตรงเป้า หรือแกว่งมาก", "CHECK"),
    ("ทำ Kaizen", "ปรับปรุงจรวดหรือวิธีปล่อย (ปีก น้ำหนักหัว จุดศูนย์ถ่วง มาตรฐานการปล่อย ฯลฯ)", "ACT"),
    ("Test After 5 ครั้ง", "ทดสอบอีก 5 รอบ กรอกใน After Test 1–5 Distance", "DO / CHECK"),
    ("ประเมินความสวยงามด้วย ChatGPT", "ถ่ายภาพจรวด ส่งให้ ChatGPT พร้อม Prompt ด้านล่าง (Section 5)", "CHECK"),
    ("บันทึก Shape / Color / Pattern", "กรอกคะแนน Shape /8, Color /6, Pattern /6 และ Paste AI Comment", "CHECK"),
    ("ระบบคำนวณคะแนน", "ทุกสูตรคำนวณอัตโนมัติ (ช่องสีฟ้า) คะแนนเต็ม 100", "—"),
    ("ดู Ranking", "ดูผลที่ Sheet 'Scoreboard' และ 'Dashboard' (เหมาะกับการฉายโปรเจกเตอร์)", "ACT / Standardize"),
]
for i, (a, b, cc) in enumerate(steps, 1): line(i, a, b, cc, 30)
row[0] += 1

section("2. วิธีใช้ไฟล์ (How to use this workbook)")
head("", "Item", "Description", "Where")
for a, b, cc in [
    ("Number of Teams", "กรอกจำนวนทีม 1–30 ตารางจะเปิดใช้งานเฉพาะจำนวนทีมที่กำหนด แถวที่เกินจะเป็นสีเทาและว่าง และไม่ถูกนำไปคำนวณ", "Team Score!C5"),
    ("Tolerance", "ช่วงที่ถือว่า 'เข้าเป้า' = Target ของทีม ± Tolerance (ใช้ค่าเดียวกันทุกทีม)", "Team Score!C6"),
    ("Team Name", "ระบบสร้าง Team 01, Team 02 … ให้อัตโนมัติ สามารถพิมพ์ชื่อทีมทับได้", "Team Score col A"),
    ("Target ของแต่ละทีม", "แต่ละทีมกรอก Target ของตัวเอง ถ้ายังว่างช่องจะเป็นสีแดง และทีมนั้นจะยังไม่ถูกคำนวณ/จัดอันดับ (ดู 'Teams missing Target' ใน Live Status)", "Team Score col B"),
    ("ช่องสีเหลือง", "ช่องกรอกข้อมูลด้วยมือ (ตัวเลขสีน้ำเงิน)", "—"),
    ("ช่องสีฟ้า", "ช่องสูตรอัตโนมัติ ถูก Lock ไว้ (Sheet Protection ไม่มีรหัสผ่าน: Review ▸ Unprotect Sheet)", "—"),
    ("เริ่มกิจกรรมใหม่", "ลบเฉพาะข้อมูลในช่องสีเหลือง (Distance, Shape/Color/Pattern, Comment) สูตรจะไม่เสีย", "—"),
]: line("•", a, b, cc, 32)
row[0] += 1

section("3. คำศัพท์ (Glossary)")
head("", "Term", "ความหมาย (สั้น ๆ เข้าใจง่าย)", "Formula")
for a, b, cc in [
    ("Accuracy (ความแม่นยำ)", "ระยะจริงใกล้เป้าหมายแค่ไหน 100% = ตรงเป้าพอดี", "MAX(0, 1 − |Actual − Target| / Target)"),
    ("Precision / Consistency (ความสม่ำเสมอ)", "ยิงหลายครั้งได้ระยะใกล้เคียงกันแค่ไหน (ไม่จำเป็นต้องตรงเป้า)", "ดูจาก Range / SD"),
    ("Range", "ระยะไกลสุด − ระยะใกล้สุด ยิ่งน้อยยิ่งสม่ำเสมอ", "MAX − MIN"),
    ("Standard Deviation (SD)", "ค่าการกระจายเฉลี่ยรอบค่าเฉลี่ย ยิ่งน้อยยิ่งนิ่ง", "STDEV.S(Test 1–5)"),
    ("MAE (Mean Absolute Error)", "ค่าเฉลี่ยว่าพลาดจากเป้ากี่เมตร", "AVERAGE(|Actual − Target|)"),
    ("Target Hit", "รอบที่ระยะอยู่ในช่วง Target ± Tolerance (Cell เป็นสีเขียว)", "|Actual − Target| ≤ Tolerance"),
    ("Kaizen (改善)", "การปรับปรุงอย่างต่อเนื่องทีละเล็กละน้อย โดยใช้ข้อมูลจริง ผ่านวงจร PDCA", "Plan → Do → Check → Act"),
]: line("•", a, b, cc, 32)
row[0] += 1

section("4. เกณฑ์การให้คะแนน (Scoring — Total 100, no Teamwork)")
head("#", "Criteria", "Calculation", "Max")
for i, (a, b, cc) in enumerate([
    ("Final Accuracy (After)", "After Average Accuracy × 30   (เช่น 98% → 29.4)", 30),
    ("Consistency (After)", "MAX(0, 20 × (1 − After Range / Target))   capped 0–20", 20),
    ("Accuracy Improvement", "15 × สัดส่วนของ 'ช่องว่างความแม่นยำ' ที่ปิดได้ = 15 × (After − Before) / (1 − Before), capped 0–15  (เช่น 82.67% → 98.80% ปิดช่องว่างได้ 93% → 13.96)", 15),
    ("Variation Reduction", "Range Reduction % × 15, capped 0–15  (ถ้า Before Range และ After Range = 0 ทั้งคู่ ได้ 15)", 15),
    ("ChatGPT Aesthetic", "Shape (/8) + Color (/6) + Pattern (/6)", 20),
], 1): line(i, a, b, cc, 34)
line("", "TOTAL", "ผลรวม 5 หัวข้อ (ไม่เกิน 100) — Total คำนวณเมื่อมีข้อมูล After อย่างน้อย 1 รอบ", 100, 22, "FFF2CC")
line("", "Rank & Tie-break", "อันดับ 1 = คะแนนสูงสุด หากเท่ากัน: ① After Avg Accuracy สูงกว่า ② After Range ต่ำกว่า ③ After MAE ต่ำกว่า ④ Aesthetic สูงกว่า", "", 34)
line("", "Reduction % เมื่อ Before = 0", "ป้องกัน Error หารด้วยศูนย์: ถ้า Before = 0 และ After = 0 → 0%, ถ้า After > 0 → −100% (แย่ลง)", "", 30)
line("", "Overall Improvement Score", "Accuracy Improvement Score + Variation Reduction Score (เต็ม 30)", 30, 22)
row[0] += 1

section("5. ChatGPT Prompt สำหรับตัดสินความสวยงาม (Copy ไปใช้ได้เลย)")
prompt = ("คุณคือกรรมการ AI สำหรับกิจกรรม Paper Rocket Kaizen Challenge\n"
          "กรุณาประเมินความสวยงามของจรวดกระดาษจากภาพ โดยใช้เกณฑ์เดียวกันทุกทีม\n\n"
          "Shape / รูปทรง — 8 คะแนน\n"
          "พิจารณาความสมมาตร ความเรียบร้อยของการพับ สัดส่วนปีกและลำตัว และความสมดุลโดยรวม\n\n"
          "Color / สีสัน — 6 คะแนน\n"
          "พิจารณาความเข้ากันของสี ความโดดเด่น ความสมดุล และความสะอาด\n\n"
          "Pattern / ลวดลาย — 6 คะแนน\n"
          "พิจารณาความคิดสร้างสรรค์ ความสวยงาม เอกลักษณ์ และความเหมาะสมกับรูปทรง\n\n"
          "ตอบ:\nShape = __ /8\nColor = __ /6\nPattern = __ /6\nTotal = __ /20\nComment:\n__________________")
r = row[0]; I.merge_cells(f"B{r}:E{r}"); I[f"B{r}"] = prompt
I[f"B{r}"].font = font(11); I[f"B{r}"].alignment = Alignment(vertical="top", wrap_text=True)
I[f"B{r}"].fill = fill("FFF2CC")
for col in "BCDE": I[f"{col}{r}"].border = BOX
I.row_dimensions[r].height = 330; row[0] += 1
r = row[0]; I.merge_cells(f"B{r}:E{r}")
I[f"B{r}"] = "Tip: แนบรูปจรวดของทุกทีมใน Chat เดียวกัน และใช้ Prompt เดิมทุกครั้ง เพื่อให้มาตรฐานการให้คะแนนเท่ากัน — นำผลไปกรอกใน Team Score คอลัมน์ AT:AX"
I[f"B{r}"].font = font(10, False, NAVY, True); I[f"B{r}"].alignment = LEFT; I.row_dimensions[r].height = 30
row[0] += 2

section("6. Color Legend")
for bg, t in [(F_IN, "Yellow + ขอบทอง + หัวคอลัมน์สีส้ม '✏ กรอก' — Input (กรอกเอง)"), (F_CALC, "Light Blue — Formula (สูตรอัตโนมัติ)"),
              (GREEN, "Green — Target Hit / Accuracy ≥ 95% / Improvement positive"),
              (LGREEN, "Light Green — Accuracy 90–94.99%"), (LYEL, "Yellow — Accuracy 80–89.99%"),
              (RED, "Red — Accuracy < 80% / Worse / Missing Target"),
              (GOLD, "Gold — Rank 1"), (SILVER, "Silver — Rank 2"), (BRONZE, "Bronze — Rank 3")]:
    r = row[0]; I[f"B{r}"].fill = fill(bg); I[f"B{r}"].border = BOX
    I.merge_cells(f"C{r}:E{r}"); I[f"C{r}"] = t; I[f"C{r}"].font = font(10); I[f"C{r}"].alignment = LEFT
    row[0] += 1
I.protection.sheet = True; I.protection.formatColumns = False; I.protection.formatRows = False

wb.active = 1
for w in wb.worksheets: w.sheet_view.tabSelected = (w.title == "Team Score")
ws.sheet_properties.tabColor = YEL; wsS.sheet_properties.tabColor = NAVY
wsD.sheet_properties.tabColor = BLUE; wsI.sheet_properties.tabColor = "70AD47"
wb.save(OUT)
print("saved", OUT)
