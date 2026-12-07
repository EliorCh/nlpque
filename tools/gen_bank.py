#!/usr/bin/env python3
"""Generate bank.js for nlpque. Every number in a solution is computed here."""
import json, math, re

REL = re.compile(r"=|<|>|\\le\b|\\ge\b|\\leq|\\geq|\\approx|\\neq|\\Longrightarrow|\\Rightarrow")
BIG = re.compile(r"\\frac|\\sum|\\prod|\\sqrt")
ASSIGN = re.compile(r"^\s*[\\A-Za-z|_^{}0-9]{1,12}\s*(=|<|>|\\approx)\s*[-+]?(\\pm)?[\d.,{}^ ]{1,12}\s*$")
def isf(t):
    t = t.replace("&lt;", "<").replace("&gt;", ">")
    if "\\cdot" not in t and ASSIGN.match(t): return False
    return bool(REL.search(t)) or (bool(BIG.search(t)) and len(t) > 12)
from fractions import Fraction as Fr
from collections import Counter

def L(s): return f'<bdi dir="ltr">{s}</bdi>'
def calc(s): return f'<div class="calc">{s}</div>'
def link(page, label="בפרק המתאים באתר הסיכום"): return f'<p class="small">הסבר מלא ומחשבון שלב אחרי שלב: <a href="../nlpsum/{page}" target="_blank">{label} ↗</a></p>'

# ---------- MED with full table and path ----------
def med_table(a, b, ci=1, cd=1, cs=2):
    M, N = len(a), len(b)
    D = [[0]*(N+1) for _ in range(M+1)]; B = [[None]*(N+1) for _ in range(M+1)]
    for i in range(M+1): D[i][0] = i*cd; B[i][0] = 'd' if i else None
    for j in range(N+1): D[0][j] = j*ci; B[0][j] = 'i' if j else B[0][j]
    for i in range(1, M+1):
        for j in range(1, N+1):
            same = a[i-1] == b[j-1]
            dg = D[i-1][j-1] + (0 if same else cs); de = D[i-1][j] + cd; ins = D[i][j-1] + ci
            m = min(dg, de, ins); D[i][j] = m
            B[i][j] = ('=' if same else 's') if dg == m else ('d' if de == m else 'i')
    i, j = M, N; path = {(M, N)}; top, bot, ops = [], [], []
    while i or j:
        o = B[i][j]
        if o in ('=', 's'): top.append(a[i-1]); bot.append(b[j-1]); ops.append(' ' if o == '=' else 's'); i -= 1; j -= 1
        elif o == 'd': top.append(a[i-1]); bot.append('*'); ops.append('d'); i -= 1
        else: top.append('*'); bot.append(b[j-1]); ops.append('i'); j -= 1
        path.add((i, j))
    top.reverse(); bot.reverse(); ops.reverse()
    h = '<table class="dp">'
    for i in range(M, -1, -1):
        h += f'<tr><th>{a[i-1] if i else "#"}</th>' + ''.join(
            f'<td class="{"fin" if (i,j)==(M,N) else "path" if (i,j) in path else ""}">{D[i][j]}</td>' for j in range(N+1)) + '</tr>'
    h += '<tr><th></th><th>#</th>' + ''.join(f'<th>{c}</th>' for c in b) + '</tr></table>'
    row = lambda x: '<div class="row">' + ''.join(f'<span>{c}</span>' for c in x) + '</div>'
    h += f'<div class="align">{row(top)}{row(["|"]*len(top))}{row(bot)}<div class="row ops">{"".join(f"<span>{c}</span>" for c in ops)}</div></div>'
    return D[M][N], h, ops

def lcs(a, b):
    M, N = len(a), len(b); D = [[0]*(N+1) for _ in range(M+1)]
    for i in range(1, M+1):
        for j in range(1, N+1):
            D[i][j] = D[i-1][j-1]+1 if a[i-1] == b[j-1] else max(D[i-1][j], D[i][j-1])
    i, j, s = M, N, []
    while i and j:
        if a[i-1] == b[j-1]: s.append(a[i-1]); i -= 1; j -= 1
        elif D[i-1][j] >= D[i][j-1]: i -= 1
        else: j -= 1
    return ''.join(reversed(s))

def med_sol(a, b):
    v, tab, ops = med_table(a, b)
    l = lcs(a, b)
    nd, ni, ns = ops.count('d'), ops.count('i'), ops.count('s')
    return v, (f'<p><b>תשובה: {v}</b></p><p><b>בדיקה מהירה:</b> כשהחלפה עולה 2, $\\text{{MED}}=M+N-2\\cdot\\text{{LCS}}$. '
               f'תת-הסדרה המשותפת הארוכה ביותר היא {L(" ".join(l))}, באורך {len(l)}, ולכן:</p>$${len(a)}+{len(b)}-2\\cdot{len(l)}={v}$$'
               f'<p><b>הטבלה המלאה</b> (המילה {L(a)} מלמטה למעלה, {L(b)} משמאל לימין). המסלול שנמצא במעקב לאחור מסומן בירוק, והיישור מתחת:</p>{tab}'
               f'<p>במסלול יש {ns} החלפות (2 כל אחת), {nd} מחיקות ו-{ni} הכנסות. בדיקה:</p>$${ns}\\cdot2+{nd}+{ni}={2*ns+nd+ni}$$' + link("med.html", "מחשבון מרחק העריכה"))

# ---------- bigram ----------
def toks(t): return re.findall(r"[a-z0-9']+|</?s>", t.lower().replace("’", "'"))
REVIEW = "A very high quality movie that doesn’t fit well in any single genre, brings together a superb cast, gives them a superb story, and probably lets you down at the end. If you liked the first one, you probably will like this one even though it is not nearly as funny as the first. Overall, this is a decent story about loss, recovery, and learning to move on again."
def bigram(corpus_tokens, sent):
    uc = Counter(corpus_tokens); bc = Counter(zip(corpus_tokens, corpus_tokens[1:]))
    w = sent.split(); fac = []; p = Fr(1)
    for x, y in zip(w, w[1:]):
        f = Fr(bc[(x, y)], uc[x]); p *= f
        fac.append((f"P({y}|{x})", f"{bc[(x,y)]}/{uc[x]}", f))
    return fac, p

Q = []
def add(**k): Q.append(k)

# =================== 2024/25 (תשפ"ה) ===================
E1 = "25A"
add(exam=E1, num="1", topic="text", points=16, type="tf", title="חוק Zipf",
    q='<p>נתונה טבלה של סטטיסטיקות מילים בקורפוס גדול מאוד: שכיחות (<bdi dir="ltr">count</bdi>), שכיחות יחסית (<bdi dir="ltr">frequency</bdi>) ודרגה (<bdi dir="ltr">rank</bdi>). מתעלמים מפיסוק, והקורפוס לא עבר עיבוד מקדים. סמנו נכון או לא נכון לכל קורפוס גדול מאוד.</p><div class="tbl"><table class="mtx"><tr><th>word</th><th>count</th><th>frequency %</th><th>rank</th></tr><tr><td>the</td><td>10216685</td><td>6.4</td><td>1</td></tr><tr><td>of</td><td>6219440</td><td>3.9</td><td>2</td></tr><tr><td>and</td><td>4737774</td><td>2.9</td><td>3</td></tr><tr><td>in</td><td>3565417</td><td>2.2</td><td>4</td></tr><tr><td>to</td><td>3337226</td><td>2.1</td><td>5</td></tr><tr><td>a</td><td>3049142</td><td>1.9</td><td>6</td></tr><tr><td>was</td><td>1977466</td><td>1.2</td><td>7</td></tr><tr><td>…</td><td></td><td></td><td></td></tr><tr><td>expanded</td><td>10311</td><td>0.00649</td><td>1350</td></tr><tr><td>love</td><td>10308</td><td>0.00648</td><td>1351</td></tr></table></div>',
    items=[("סכום עמודת count שווה למספר המילים הכולל בדאטה.", True, "כל מופע של כל מילה נספר בשורה שלה בדיוק פעם אחת."),
           ("בקורפוס גדול מספיק frequency·rank הוא בערך קבוע $A$, ו-$A$ אוניברסלי (דומה בכל השפות).", True, "זה חוק Zipf עם $k=1$, שמתקיים בכל השפות הטבעיות."),
           ("בקורפוס גדול מספיק frequency·rank הוא בערך קבוע $A$, ו-$A$ משתנה בין שפה לשפה.", False, "סותר את הטענה הקודמת: לפי ההרצאה הקבוע אוניברסלי."),
           ("המילה בדרגה $N$ מופיעה פי 8.6 יותר מהמילה בדרגה $3N$.", False, "$f(N)/f(3N)=\\frac{a/N}{a/(3N)}=3$. פי 3. (8.6 הוא בערך הקבוע $f\\cdot r$ עצמו בטבלה.)"),
           ("לגרף frequency מול rank יש צורה של חוק חזקה, כאשר $k$ משתנה בין שפה לשפה: $$f(x)=ax^{-k}$$", False, "בשפה טבעית $k=1$."),
           ("אחרי log-log scale, frequency·rank הופך לקבוע לכל $k$ בחוק: $$f(x)=ax^{-k}$$", False, "המכפלה קבועה רק כש-$k=1$, וזה בלי קשר ל-log. log-log רק הופך את העקומה לקו ישר עם שיפוע $-k$.")],
    sol=link("text.html#zipf", "פרק 2, חוק Zipf"))
for k, (a, b) in enumerate([("book", "back"), ("faculty", "facility"), ("innovation", "notation"), ("comparison", "comprehension")]):
    v, s = med_sol(a, b)
    add(exam=E1, num=f"2{'אבגד'[k]}", topic="med", points=None if k else 10, type="open", title=f"מרחק עריכה: {a} ← {b}",
        q=f'<p>בהינתן מחיר הכנסה 1, מחיר מחיקה 1 ומחיר החלפה 2, חשבו את {L(f"MED({a}, {b})")}.</p>',
        hints=["כשהחלפה עולה 2, כדאי למצוא קודם את תת-הסדרה המשותפת הארוכה ביותר (LCS): כל אות שלא בה נמחקת או מוכנסת."], sol=s)
fac1, p1 = bigram(toks(REVIEW), "you probably will like this one")
fac2, p2 = bigram(toks(REVIEW), "as funny as the first")
def bsol(fac, p):
    return calc("\n".join(f"{n} = {c}" for n, c, _ in fac) + f"\n\nP = {' · '.join(c for _, c, _ in fac)} = {p}")
add(exam=E1, num="3", topic="ngram", points=10, type="open", title="הסתברות bigram על ביקורת סרט",
    q=f'<p>נתון קורפוס קטן, ביקורת על סרט באנגלית:</p><p class="corpus">{REVIEW}</p><p>במודל {L("bigram")} בלי החלקה, ובהתעלמות מסימני פיסוק, חשבו את ההסתברות של המשפטים הבאים. אין צורך לעבוד בלוג.</p>',
    parts=[dict(label="סעיף א", q=f'<p class="ph">סעיף א</p><p>{L("P(you probably will like this one)")}</p>', hints=["סופרים כמה פעמים מופיעה כל מילה, וכמה פעמים מופיע כל זוג צמוד. כמו בפתרון הרשמי, בלי גורם למילה הראשונה."],
                sol=f'<p><b>תשובה: {p1}</b> (בפתרון הרשמי גם 1/24 התקבל)</p><p>ספירות: {L("you")} ×3, {L("probably")} ×2, {L("will")} ×1, {L("like")} ×1, {L("this")} ×2.</p>' + bsol(fac1, p1)),
           dict(label="סעיף ב", q=f'<p class="ph">סעיף ב</p><p>{L("P(as funny as the first)")}</p>', hints=[f"{L('the')} מופיעה 3 פעמים בקורפוס. כמה מהן לפני {L('first')}?"],
                sol=f'<p><b>תשובה: {p2}</b></p><p>ספירות: {L("as")} ×2, {L("funny")} ×1, {L("the")} ×3, {L("the first")} ×2.</p>' + bsol(fac2, p2) + link("ngram.html#tool", "מחשבון ה-bigram"))])
add(exam=E1, num="4", topic="vectors", points=8, type="open", title="TF×IDF",
    q='<p>הסבירו מהי מטרת הקידוד TF×IDF ולמה משמש החלק של IDF בחישוב. תנו דוגמה ממשית עם מילים.</p>',
    hints=["מה קורה ל-IDF של מילה שמופיעה בכל המסמכים?"],
    sol='<p><b>המטרה:</b> לייצג מסמך כווקטור שבו המשקל של כל מילה משקף כמה היא חשובה <b>למסמך הזה</b>: כמה היא תדירה בו (TF) וכמה היא נדירה באוסף (IDF).</p><p><b>IDF</b> מוריד את המשקל של מילים שמופיעות בהרבה מסמכים, כי הן לא עוזרות להבחין בין מסמכים: $IDF=\\log\\frac{N}{DF_t}$.</p><p><b>דוגמה:</b> באוסף של 1,000 כתבות, <bdi dir="ltr">the</bdi> מופיעה בכולן: $IDF=\\log1=0$, והמשקל שלה 0 בכל כתבה. <bdi dir="ltr">astronomy</bdi> מופיעה ב-14 כתבות: $IDF=\\log\\frac{1000}{14}\\approx1.85$. בכתבה שמזכירה אותה 12 פעמים: $\\log13\\cdot1.85\\approx2.06$. היא זו שמבדילה את הכתבה ככתבה על חלל.</p>' + link("vectors.html#tfidf", "פרק 6, TF-IDF"))
NBQ = '<p>אלגוריתם סיווג טקסטים {nb} משתמש בחישוב הבא לבחירת המחלקה:</p>$$c=\\arg\\max_c P(c)\\prod_{{i=1}}^{{n}}P(w_i\\mid c)$$'.format(nb=L("naive Bayes"))
NBA = dict(label="סעיף א", q='<p class="ph">סעיף א</p><p>מהי ההנחה המפשטת של האלגוריתם (למה הוא נקרא naive)?</p>', hints=["מה ההנחה על הקשר בין המילים בטקסט?"],
           sol='<p>הנחת ה-<bdi dir="ltr">bag of words</bdi>: <b>אי-תלות מוחלטת בין המילים</b> בטקסט, בהינתן המחלקה. המודל מתעלם מסדר המילים ומהקשרים ביניהן, ולכן אפשר לפרק את $P(w_1,\\ldots,w_n\\mid c)$ למכפלה $\\prod_iP(w_i\\mid c)$.</p>')
NBB = dict(label="סעיף ב", q='<p class="ph">סעיף ב</p><p>תנו דוגמה למשפט קצר באנגלית לניתוח סנטימנט (חיובי, שלילי, ניטרלי) שעלול להיות מסווג למחלקה <b>שגויה</b> במודל כפי שנלמד, אבל הסיכוי שלו להיות מסווג נכון היה גדל משמעותית בלי ההנחה המפשטת. הסבירו בקצרה.</p>', hints=["חפשו משפט שבו מילה אחת משנה את המשמעות של מילה אחרת."],
           sol='<p>״<bdi dir="ltr">The movie was not good at all</bdi>״. המילה <bdi dir="ltr">good</bdi> מושכת את הסיווג לחיובי, ו-<bdi dir="ltr">not</bdi> נספרת בנפרד, בלי שהמודל יודע שהיא שוללת את <bdi dir="ltr">good</bdi>. מודל שמתחשב בתלות בין המילים (למשל בצירוף <bdi dir="ltr">not good</bdi>) היה מסווג נכון: שלילי. דוגמאות נוספות: ״<bdi dir="ltr">Not bad at all</bdi>״ (חיובי), ״<bdi dir="ltr">I expected a great film, but it was boring</bdi>״.</p>' + link("nb.html#naive", "פרק 5"))
add(exam=E1, num="5", topic="nb", points=10, type="open", title="Naive Bayes: ההנחה המפשטת", q=NBQ, parts=[NBA, NBB])
CM = [[50, 10, 10], [20, 50, 20], [5, 5, 50]]
cmq = '<div class="tbl"><table class="mtx"><tr><th></th><th>predicted A</th><th>predicted B</th><th>predicted C</th></tr>' + ''.join(f'<tr><th>actual {"ABC"[i]}</th>' + ''.join(f'<td>{v}</td>' for v in r) + '</tr>' for i, r in enumerate(CM)) + '</table></div>'
add(exam=E1, num="6", topic="vectors", points=15, type="open", title="מטריצת confusion לשלוש מחלקות",
    q='<p>במשימת סיווג לשלוש מחלקות התקבלה מטריצת confusion:</p>' + cmq + '<p>חשבו: (1) מספר הדוגמאות הכולל (2) מספר הדוגמאות ששייכות בפועל ל-B (3) precision של A (4) recall של A (5) precision של C (6) recall של C (7) accuracy.</p>',
    hints=["שורה = המחלקה האמיתית, עמודה = מה שנחזה. precision מחלקים בסכום העמודה, recall בסכום השורה."],
    sol=calc("1. total        = 70 + 90 + 60          = 220\n2. actual B     = 20 + 50 + 20          = 90\n3. precision A  = 50 / (50 + 20 + 5)    = 50/75 ≈ 0.667\n4. recall A     = 50 / (50 + 10 + 10)   = 50/70 ≈ 0.714\n5. precision C  = 50 / (10 + 20 + 50)   = 50/80 = 0.625\n6. recall C     = 50 / (5 + 5 + 50)     = 50/60 ≈ 0.833\n7. accuracy     = (50 + 50 + 50) / 220  = 150/220 ≈ 0.682") + link("vectors.html#eval", "מחשבון מטריצת confusion"))
add(exam=E1, num="7", topic="pos", points=6, type="open", title="סימונים בתרשים HMM",
    q='<p>בתרשים כללי של HMM לתיוג חלקי דיבר יש מצבים $q_1,q_2,q_3$, מצב התחלה $\\pi$ עם חצים לכל המצבים, חצים בין המצבים, ולכל מצב חצים לתצפיות $o_1,\\ldots,o_m$. הסבירו במשפט את משמעות הסימונים: $\\pi_3$, $a_{12}$, $b_2(o_1)$.</p>',
    hints=["שלושה סוגי הסתברויות ב-HMM: התחלה, מעבר, פליטה."],
    sol='<ul><li>$\\pi_3$: ההסתברות שהשרשרת <b>מתחילה</b> במצב $q_3$, כלומר שהתגית של המילה הראשונה היא $q_3$.</li><li>$a_{12}$: ההסתברות ל<b>מעבר</b> מהמצב $q_1$ למצב $q_2$: שאחרי התגית $q_1$ תבוא התגית $q_2$.</li><li>$b_2(o_1)$: הסתברות ה<b>פליטה</b>: ההסתברות שהמצב $q_2$ מייצר את התצפית $o_1$, כלומר שהמילה $o_1$ מופיעה עם התגית $q_2$.</li></ul>' + link("pos.html#hmm", "פרק 7"))
add(exam=E1, num="8", topic="vectors", points=10, type="multi", title="מדידת דמיון סמנטי",
    q='<p>נתונים שני וקטורים $V_1$ ו-$V_2$ שמייצגים שתי מילים. השיטה הטובה למדוד דמיון סמנטי (מילים שנוטות להופיע בהקשרים דומים) היא (סמנו את כל הנכונות):</p>',
    options=["$\\cos(V_1,V_2)$", "מכפלה פנימית $V_1\\cdot V_2$", "מכפלה פנימית $V_1\\cdot V_2$ כששני הווקטורים מנורמלים לווקטורי יחידה", "$\\frac{V_1\\cdot V_2}{\\lVert V_1\\rVert\\,\\lVert V_2\\rVert}$, כש-$\\lVert V\\rVert$ היא הנורמה הסטנדרטית", "כל התשובות נכונות"],
    correct=[0, 2, 3], hints=["אילו מהביטויים זהים זה לזה?"],
    sol='<p>א, ג ו-ד הם אותו מדד: קוסינוס הוא בדיוק מכפלה פנימית של וקטורים מנורמלים. מכפלה פנימית בלי נרמול (ב) תלויה באורך הווקטורים, ולכן מילים נפוצות (וקטורים ארוכים) ייראו דומות להכול.</p>' + link("vectors.html#sim", "פרק 6"))
from nltk import Tree as _T
import io as _io, contextlib as _cl, html as _html
def _pp(x):
    f=_io.StringIO()
    with _cl.redirect_stdout(f): _T.fromstring(x).pretty_print()
    return _html.escape(f.getvalue().rstrip("\n"))
TREE = '<pre class="tree">' + _pp("(TOP (S (NP (PRP He)) (VP (VBZ 's) (ADJP (JJ smart) (RB enough) (S (VP (TO to) (VP (VB say) (SBAR (S (NP (DT that)) (VP (VBZ matters) (PP (IN to) (NP (PRP me))))))))))) (. .)))") + '</pre>'
add(exam=E1, num="9", topic="parsing", points=7, type="open", title="עץ תחביר",
    q='<p>נתון עץ תחביר של משפט באנגלית:</p>' + TREE,
    parts=[dict(label="סעיף א", q='<p class="ph">סעיף א</p><p>תרגמו את המשפט לעברית בצורה שמשקפת את המשמעות שלו בדיוק.</p>', hints=["מה התגית של that בעץ? האם היא מילת קישור?"],
                sol='<p>״הוא מספיק חכם כדי להגיד שזה חשוב לי״. <bdi dir="ltr">that</bdi> מתויג <bdi dir="ltr">DT</bdi> (״זה״), ומשמש נושא של <bdi dir="ltr">that matters to me</bdi>.</p>'),
           dict(label="סעיף ב", q='<p class="ph">סעיף ב</p><p>בצעו שינוי קל במשפט (החלפת מיקום מילים) כך שלמשפט החדש תהיה משמעות הגיונית, אבל עץ תחביר אחר.</p>', hints=["נסו להזיז את to me."],
                sol='<p>לפי הפתרון הרשמי היו הרבה הצעות, ורובן קיבלו ניקוד מלא. דוגמה: <bdi dir="ltr">He ’s smart enough to say to me that matters</bdi>: ה-PP <bdi dir="ltr">to me</bdi> מחובר עכשיו לפועל <bdi dir="ltr">say</bdi> ולא ל-<bdi dir="ltr">matters</bdi>.</p>' + link("parsing.html#practice", "פרק 9"))])
add(exam=E1, num="10א", topic="neural", points=8, type="mcq", title="cross-entropy",
    q='<p>סטודנט בנה מסווג טקסט מבוסס רשת נוירונים עם 10 מחלקות. לדוגמת אימון מסוימת ניתנה הסתברות זהה לכל אחת מעשר המחלקות ביציאה משכבת ה-softmax. מה ערך השגיאה לפי cross-entropy עבור הדוגמה?</p>',
    options=["$-\\log(10)$", "$-0.1\\cdot\\log(1)$", "$-\\log(0.1)$", "$-10\\cdot\\log(0.1)$"], correct=2, hints=["$y_{true}$ הוא one-hot. איזה איבר אחד נשאר בסכום?"],
    sol='<p>$L=-\\sum_iy^{(i)}_{true}\\log y^{(i)}_{pred}=-\\log y^{(c)}_{pred}=-\\log0.1$. (א) שלילי, וטעות לא שלילית. (ב) שווה 0. (ד) סוכם את כל המחלקות, אבל רק הנכונה תורמת.</p>' + link("neural.html#ce", "פרק 10"))
add(exam=E1, num="10ב", topic="neural", type="open", title="יתרונות מודל שפה נוירוני",
    q='<p>מהם היתרונות המרכזיים של מודלי שפה מבוססי רשתות נוירונים על מודלי שפה מסוג n-gram? ציינו שתי נקודות.</p>', hints=["מה קורה ב-n-gram לרצף שלא נראה, ומה קורה במודל עם embeddings?"],
    sol='<ul><li><b>הכללה:</b> מילים דומות מקבלות ייצוגים (embeddings) קרובים, ולכן מה שנלמד על רצף אחד עובר לרצפים דומים שלא נראו באימון.</li><li><b>אין דלילות ואפסים:</b> softmax נותן הסתברות חיובית לכל מילה בלי החלקה ידנית, ומספר הפרמטרים לא מתפוצץ עם אורך ההקשר (בניגוד לטבלה בגודל $|V|^n$).</li></ul>' + link("neural.html", "פרק 10"))

# =================== 2025/26 (תשפ"ו) ===================
E2 = "26A"
add(exam=E2, num="1", topic="text", points=10, type="tf", title="BPE",
    q='<p>אילו מהטענות מתארות נכון את אלגוריתם <bdi dir="ltr">byte-pair encoding (BPE)</bdi>? סמנו נכון או לא נכון.</p>',
    items=[("האלגוריתם מנתח סטטיסטיקות של הופעת תווים יחד וממזג זוגות tokens סמוכים, את הפחות שכיחים (לפי הדאטה), כדי לצמצם את גודל אוצר המילים.", False, "ממזגים את הזוגות <b>הנפוצים</b>, ואוצר המילים <b>גדל</b> בטוקן אחד בכל מיזוג."),
           ("האלגוריתם מתחיל ב-tokens ברמת מילה ומפצל אותם רקורסיבית ליחידות קטנות יותר לפי השכיחות שלהן, עד רמת התו.", False, "הכיוון הפוך: מתחילים מתווים ומאחדים."),
           ("האלגוריתם מתחיל באוצר מילים של כל התווים הבודדים, וממזג איטרטיבית זוגות tokens סמוכים הנפוצים ביותר, וכל token ממוזג נוסף לאוצר המילים.", True, "זה בדיוק האלגוריתם."),
           ("האלגוריתם מבצע K איטרציות של פיצול על tokens ברמת מילה, ובכל איטרציה ה-token הפחות נפוץ מפורק ליחידות ברמת התו.", False, "אין פיצולים ב-BPE."),
           ("זו שיטת tokenization שמתחילה מיחידות ברמת התו ובונה אוצר מילים בגודל N + K באמצעות K פעולות מיזוג איטרטיביות לפי שכיחות.", True, "N תווים בהתחלה, ועוד טוקן אחד לכל אחד מ-K המיזוגים.")],
    sol=link("text.html#bpe", "פרק 2, BPE עם מחשבון מיזוגים"))
for k, (a, b) in enumerate([("display", "playdate"), ("innovation", "annotation"), ("production", "comprehension")]):
    v, s = med_sol(a, b)
    add(exam=E2, num=f"2{'אבג'[k]}", topic="med", points=None if k else 8, type="open", title=f"מרחק עריכה: {a} ← {b}",
        q=f'<p>בהינתן מחיר הכנסה 1, מחיר מחיקה 1 ומחיר החלפה 2, חשבו את {L(f"MED({a}, {b})")}.</p>',
        hints=["מצאו את ה-LCS: האותיות שנשארות במקומן, באותו סדר."], sol=s)
add(exam=E2, num="3", topic="ngram", points=10, type="multi", title="משימת cloze",
    q='<p>נתון דאטהסט טקסטואלי גדול, קטע טקסט עם מילים חסרות ו״מחסן מילים״ לשיבוץ. רוצים לפתור את משימת ה-cloze בצורה הטובה ביותר. למשל: <bdi dir="ltr">Our family gathered for lighting Hanukkah ____ last Friday</bdi>. נרצה להשלים <bdi dir="ltr">candles</bdi> מתוך המחסן. סמנו את כל התשובות הנכונות:</p>',
    options=["מודל unigram יבחר את המילה עם ההסתברות הגבוהה ביותר בדאטהסט, בלי תלות בהקשר", "תמיד נעדיף מודל trigram על מודל bigram, גם אם רצף ההקשר לא הופיע בקורפוס", "מודל bigram יחשב (בין היתר) את $P(w_{t-1}\\mid w_t)$ לכל מועמד למילה החסרה", "לביצוע החלקה (כמו add-k smoothing) חשיבות רבה יותר כשהדאטהסט קטן יחסית", "כל התשובות (א–ד) נכונות", "אין אף תשובה נכונה"],
    correct=[0, 3], hints=["בדקו את כיוון ההתניה ב-bigram, ומה קורה ל-trigram כשההקשר לא נראה."],
    sol='<ul><li>(א) נכון: unigram לא מסתכל על ההקשר.</li><li>(ב) לא נכון: אם <bdi dir="ltr">lighting Hanukkah</bdi> לא הופיע, כל הסתברויות ה-trigram 0, ו-bigram עדיף.</li><li>(ג) לא נכון: bigram מחשב $P(w_t\\mid w_{t-1})$, המילה בהינתן הקודמת.</li><li>(ד) נכון: בקורפוס קטן יותר צירופים חסרים.</li></ul>' + link("ngram.html#practice", "פרק 4"))
add(exam=E2, num="4", topic="nb", points=10, type="open", title="Naive Bayes: ההנחה המפשטת", q=NBQ, parts=[NBA, NBB])
add(exam=E2, num="5", topic="vectors", points=18, type="tf", title="סיווג ו-term-document matrix",
    q='<p>לכל אחת מהטענות סמנו נכון או לא נכון, והסבירו בקצרה.</p>',
    items=[("מסווג טקסטים שאומן על כתבות ספורט צפוי להכליל היטב על ביקורות קולנוע, כל עוד שתי המשימות משתמשות באותו אוצר מילים (lexicon).", False, "domain shift: אותו לקסיקון לא אומר אותה התפלגות. מילים מתנהגות אחרת בכל תחום, והמשימה שונה."),
           ("מסווג naive Bayes שאומן על טקסטים קצרים (למשל פסקה) סביר שייכשל בסיווג טקסטים ארוכים יותר (למשל מסמך) מאותו התחום.", False, "$P(w\\mid c)$ מוגדר לכל מילה ולא תלוי באורך הטקסט. טקסט ארוך רק נותן יותר ראיות. מאותו תחום, אין סיבה לכישלון."),
           ("בשיטת ייצוג term-document matrix, כל מסמך מיוצג כווקטור שאורכו שווה לגודל אוצר המילים.", True, "עמודה לכל מסמך, שורה לכל מילה."),
           ("הגדלת אוצר המילים בייצוג term-document matrix עלולה להקשות על אימון מסווג, במונחי זמן ואיכות.", True, "וקטורים ארוכים ודלילים יותר: יותר פרמטרים, יותר זמן, וסכנת התאמת-יתר. לכן בוחרים מאפיינים (χ²)."),
           ("המעבר מ-TF ל-TF-IDF נועד לשפר את איכות ייצוג המסמכים בהתחשב במילים שכיחות שאינן אינפורמטיביות למשימה.", True, "זה תפקיד ה-IDF."),
           ("שני מסמכים שונים תמיד יקבלו ייצוג שונה ב-term-document matrix בשיטת TF-IDF.", False, "<bdi dir=\"ltr\">dog bites man</bdi> ו-<bdi dir=\"ltr\">man bites dog</bdi> מקבלים אותו וקטור: הסדר לא נשמר.")],
    sol=link("vectors.html", "פרק 6"))
add(exam=E2, num="6", topic="semantics", points=6, type="tf", title="co-occurrence ו-word2vec",
    q='<p>סמנו נכון או לא נכון:</p>',
    items=[("בשיטת word co-occurrence matrix, מילים בעלות משמעות דומה מקבלות וקטורים דומים, כי בבניית המטריצה המודל בונה ייצוגים דומים למילים שמופיעות בהקשרים דומים.", True, "השורה של כל מילה היא ספירת ההקשרים שלה."),
           ("בשיטת word2vec מילים בעלות משמעות דומה מקבלות וקטורים דומים, כי באימון המודל לומד למפות מילים שמופיעות בהקשרים לשוניים דומים לווקטורים שמייצרים תחזיות דומות של מילות ההקשר.", True, "זה מנגנון ה-skip-gram."),
           ("בשיטת word2vec הדמיון בין הווקטורים נובע מכך שהמודל מקבץ מילים לפי משמעות סמנטית כפי שהיא נלמדה ב-word co-occurrence matrix.", False, "word2vec לא משתמש במטריצת ספירות. הוא לומד ממשימת חיזוי ישר מהטקסט.")],
    sol=link("semantics.html#exam", "פרק 8"))
add(exam=E2, num="7", topic="semantics", points=10, type="open", title="הופעה משותפת מול הקשר דומה",
    q='<p>נתונה הטענה: ״עבור המילים $w_1,w_2,w_3$ וקורפוס גדול לאימון word2vec: אם $w_1$ ו-$w_2$ לעולם לא מופיעות יחד באותו משפט, ולעומת זאת $w_1$ ו-$w_3$ מופיעות יחד במשפטים רבים, אז בסבירות גבוהה מאוד</p>$$\\cos(\\text{emb}(w_1),\\text{emb}(w_3))>\\cos(\\text{emb}(w_1),\\text{emb}(w_2))\\text{״}$$<p>ציינו אם הטענה נכונה, והסבירו כולל דוגמה.</p>',
    hints=["מה גורם לשתי מילים לקבל ייצוג דומה: שהן מופיעות יחד, או שהן מופיעות ליד אותן מילים?"],
    sol='<p><b>הטענה לא נכונה.</b> מילים עם ייצוג דומה הן מילים שמופיעות ב<b>הקשרים דומים</b>, לא בהכרח באותו משפט.</p><p><b>דוגמה:</b> <bdi dir="ltr">beautiful</bdi> ו-<bdi dir="ltr">wonderful</bdi> מופיעות בהקשרים דומים מאוד, וייתכן שאף פעם לא יחד. לעומת זאת <bdi dir="ltr">very</bdi> מופיעה הרבה יחד עם <bdi dir="ltr">beautiful</bdi>, אבל הייצוגים שלהן שונים מאוד, ורחוקים זה מזה יותר מאלה של <bdi dir="ltr">beautiful</bdi> ו-<bdi dir="ltr">wonderful</bdi>.</p>' + link("semantics.html#exam", "פרק 8"))
add(exam=E2, num="8", topic="parsing", points=10, type="multi", title="אלגוריתם CKY",
    q='<p>התייחסו לאלגוריתם CKY לפענוח תחבירי כפי שנלמד. סמנו את כל התשובות הנכונות:</p>',
    options=["CKY יכול לפענח כל דקדוק חסר-הקשר בלי צורך בהמרה מוקדמת", "CKY פועל מלמעלה למטה (top-down) ומנסה לנחש מבנים תחביריים אפשריים", "CKY משתמש בתכנות דינמי ובונה ניתוחים לתת-מקטעים של המשפט, מהקטנים לגדולים", "אם יש כמה ניתוחים תחביריים אפשריים לאותו משפט, CKY יכול לייצג את כולם בטבלה לפני שלב הבחירה הסופית", "CKY מבטיח למצוא את העץ התחבירי הנכון מבחינת משמעות המשפט"],
    correct=[2, 3], hints=["באיזו צורה הדקדוק צריך להיות? ובאיזה כיוון ממלאים את הטבלה?"],
    sol='<ul><li>(א) לא: צריך CNF.</li><li>(ב) לא: מלמטה למעלה, ובאופן שיטתי, בלי ניחוש.</li><li>(ג) כן.</li><li>(ד) כן: בתא יכולים להיות כמה משתנים מכמה חלוקות.</li><li>(ה) לא: CKY רק בודק דקדוקיות. עמימות נשארת.</li></ul>' + link("parsing.html#cky", "פרק 9, CKY עם מחשבון"))
add(exam=E2, num="9", topic="neural", points=8, type="multi", title="מודל שפה feed-forward",
    q='<p>נתון מודל שפה מבוסס <bdi dir="ltr">feed forward neural network</bdi>. בהינתן דאטהסט גדול מספיק לאימון, המודל יכליל טוב יותר ממודל n-gram למילים <u>שלא הופיעו</u> בקורפוס האימון, כי (סמנו את כל התשובות הנכונות):</p>',
    options=["מודל כזה תמיד משתמש בהקשר (גודל חלון) גדול יותר ממודלי n-gram", "פונקציית softmax מבטיחה הסתברויות מדויקות יותר ממודלי n-gram (עבור אותו דאטהסט)", "מודל כזה מאפשר לייצג מילים דומות בייצוגים קרובים, וכך לנצל דמיון סמנטי גם ברצפים שלא נצפו באימון", "כל התשובות (א–ג) נכונות"],
    correct=[2], hints=["מה מאפשר לו ״להעביר ידע״ ממילה אחת לאחרת?"],
    sol='<p>רק ג. (א) לחלון יש גודל קבוע, ואפשר שיהיה זהה ל-n-gram. (ב) softmax רק הופך ציונים להתפלגות, ולא מבטיח דיוק.</p>' + link("neural.html#ffnn", "פרק 10"))
def sm(v, T=1):
    e = [math.exp(x/T) for x in v]; s = sum(e); return [x/s for x in e], e, s
o1, e1, s1 = sm([0, 1, 2], 1); o2, e2, s2 = sm([0, 1, 2], 2)
add(exam=E2, num="10", topic="neural", points=10, type="multi", title="softmax עם טמפרטורה",
    q='<p>סטודנט בנה מסווג טקסט מבוסס רשת נוירונים, ומשתמש ב-softmax בשכבת הפלט כדי לחשב הסתברויות לדגימת המילה הבאה. ללקסיקון של שלוש מילים בלבד הוא קיבל וקטור ממשי $[0,1,2]$ <u>לפני</u> הפעלת softmax. הוא מפעיל את הפונקציה פעם עם טמפרטורה $\\theta=1$ ומקבל $O_1$, ופעם עם $\\theta=2$ ומקבל $O_2$. מה ניתן לומר על $O_2$ לעומת $O_1$? סמנו את כל הנכונות:</p>',
    options=["ההסתברות של המילה הסבירה ביותר תגדל ב-$O_2$, וההתפלגות כולה תהיה ״חדה״ יותר", "ההסתברויות ב-$O_2$ מתקרבות זו לזו, וההתפלגות תהיה ״שטוחה״ יותר", "$O_2$ לא תשתנה לעומת $O_1$, כי softmax לא תלויה בטמפרטורה", "ההסתברות של המילה הראשונה תהיה 0 בשני הפלטים", "אף אחת מהתשובות אינה נכונה"],
    correct=[1], hints=["חלקו את הווקטור ב-2 לפני softmax, ובדקו מה קורה לפערים."],
    sol=calc(f"θ=1: e^0={e1[0]:.3f}, e^1={e1[1]:.3f}, e^2={e1[2]:.3f}, Σ={s1:.3f}  →  O1 = [{o1[0]:.3f}, {o1[1]:.3f}, {o1[2]:.3f}]\nθ=2: e^0={e2[0]:.3f}, e^0.5={e2[1]:.3f}, e^1={e2[2]:.3f}, Σ={s2:.3f}  →  O2 = [{o2[0]:.3f}, {o2[1]:.3f}, {o2[2]:.3f}]") +
        f'<p>הסבירה ביותר ירדה מ-{o1[2]:.3f} ל-{o2[2]:.3f}: ההתפלגות שטוחה יותר (ב). softmax לעולם לא נותנת 0, כי $e^0=1$.</p>' + link("neural.html#temp", "מחשבון הטמפרטורה"))

# =================== variations in the style of the midterm ===================
V = "VAR"
def var(**k): add(exam=V, **k)
n = [0]
def nn(): n[0] += 1; return str(n[0])

# --- text
var(num=nn(), topic="text", type="tf", title="Zipf ו-Heaps",
    q='<p>סמנו נכון או לא נכון.</p>',
    items=[("לפי חוק Zipf, המילה בדרגה 2 מופיעה בערך חצי מהפעמים של המילה בדרגה 1.", True, "$f(2)/f(1)=\\frac{a/2}{a/1}=\\frac12$."),
           ("בגרף log(frequency) מול log(rank) מתקבל בערך קו ישר עם שיפוע 1-.", True, "$\\log f=\\log a-1\\cdot\\log r$."),
           ("לפי חוק Heaps, אחרי כמה מיליוני מילים אוצר המילים מפסיק לגדול.", False, "הוא גדל לאט יותר ($\\beta<1$), אבל ממשיך לגדול: שמות, שגיאות כתיב, מספרים."),
           ("בחוק Heaps, $|V|=kN^\\beta$, הקבועים $k$ ו-$\\beta$ שונים בין שפות.", True, "כך נאמר בהרצאה."),
           ("חוק Zipf מתקיים רק בשפות טבעיות.", False, "הוא מופיע גם באותיות, בשפות פורמליות, באקורדים במוזיקה ובשפה של לווייתנים ודולפינים.")],
    sol=link("text.html#zipf"))
var(num=nn(), topic="text", type="open", title="חישוב לפי Zipf",
    q='<p>בקורפוס גדול, המילה בדרגה 10 מופיעה 2,000 פעמים. לפי חוק Zipf, כמה פעמים בערך תופיע המילה בדרגה 40? ובדרגה 5?</p>', hints=["מה קבוע בחוק?"],
    sol='<p>$f\\cdot r$ קבוע: $2000\\cdot10=20{,}000$. בדרגה 40: $20{,}000/40=500$. בדרגה 5: $20{,}000/5=4{,}000$.</p>' + link("text.html#zipf"))
var(num=nn(), topic="text", type="open", title="חישוב לפי Heaps",
    q='<p>בקורפוס עם $k=40$ ו-$\\beta=0.7$ בחוק Heaps: כמה types צפויים ב-$N=10^6$ tokens? ופי כמה יגדל אוצר המילים אם הקורפוס יגדל פי 4?</p>', hints=["$|V|=kN^{\\beta}$"],
    sol=f'$$|V|=40\\cdot(10^6)^{{0.7}}=40\\cdot10^{{4.2}}\\approx{40*10**4.2:,.0f}$$<p>הגדלה פי 4 מגדילה את אוצר המילים פי $4^{{0.7}}\\approx{4**0.7:.2f}$ בלבד.</p>' + link("text.html#heaps"))
var(num=nn(), topic="text", type="mcq", title="גודל אוצר המילים ב-BPE",
    q='<p>בדאטהסט מסוים, הפיצול הראשוני לתווים נתן אוצר מילים בגודל 70. מריצים BPE עם $K=500$ איטרציות מיזוג. מה גודל אוצר המילים הסופי?</p>',
    options=["500", "70", "570", "תלוי בדאטהסט"], correct=2, hints=["כמה טוקנים מוסיפה כל איטרציה, וכמה היא מוחקת?"],
    sol='<p>כל מיזוג מוסיף בדיוק טוקן אחד ולא מוחק אף טוקן (התווים הבודדים נשארים, כדי שתמיד אפשר יהיה לפצל מילה חדשה): $70+500=570$.</p>' + link("text.html#bpe"))
var(num=nn(), topic="text", type="open", title="אימון BPE ופיצול מילה חדשה",
    q='<p>אמנו BPE על המשפט <bdi dir="ltr">low low low lower lowest newest newest</bdi> עם $K=5$ (מוסיפים <bdi dir="ltr">_</bdi> בתחילת כל מילה, ובשוויון בוחרים את הזוג שמופיע ראשון בקורפוס). כתבו את חוקי המיזוג, ואת הפיצול של <bdi dir="ltr">slowest</bdi>.</p>',
    hints=["ספרו כמה פעמים מופיעה כל מילה, וכמה פעמים מופיע כל זוג סמוך, כפול מספר ההופעות."],
    sol='<p>ספירות המילים: <bdi dir="ltr">low</bdi> ×3, <bdi dir="ltr">newest</bdi> ×2, <bdi dir="ltr">lower</bdi> ×1, <bdi dir="ltr">lowest</bdi> ×1. הזוגות <bdi dir="ltr">(_, l), (l, o), (o, w)</bdi> מופיעים 5 פעמים כל אחד.</p><ol><li><bdi dir="ltr">_ + l → _l</bdi> (5)</li><li><bdi dir="ltr">_l + o → _lo</bdi> (5)</li><li><bdi dir="ltr">_lo + w → _low</bdi> (5)</li><li><bdi dir="ltr">e + s → es</bdi> (3)</li><li><bdi dir="ltr">es + t → est</bdi> (3)</li></ol><p><bdi dir="ltr">slowest</bdi>: מ-<bdi dir="ltr">_ s l o w e s t</bdi> רק חוקים 4 ו-5 חלים (חוק 1 צריך <bdi dir="ltr">_</bdi> ואחריו <bdi dir="ltr">l</bdi>), ומתקבל <bdi dir="ltr">_ s l o w est</bdi>: שישה טוקנים.</p>' + link("text.html#bpe", "מחשבון ה-BPE"))
var(num=nn(), topic="text", type="open", title="tokens ו-types",
    q='<p>כמה tokens וכמה types יש במשפט הבא (בלי סימני פיסוק, בלי הבחנה בין אותיות גדולות לקטנות)?</p><p class="corpus">The cat sat on the mat and the dog sat on the cat.</p>', hints=["type = מילה שונה."],
    sol='<p>tokens: <bdi dir="ltr">the cat sat on the mat and the dog sat on the cat</bdi> = 13. types: <bdi dir="ltr">the, cat, sat, on, mat, and, dog</bdi> = 7 (<bdi dir="ltr">the</bdi> ×4, <bdi dir="ltr">cat</bdi> ×2, <bdi dir="ltr">sat</bdi> ×2, <bdi dir="ltr">on</bdi> ×2).</p>' + link("text.html#types"))

# --- MED
for a, b in [("kitten", "sitting"), ("corpus", "corpora"), ("listen", "silent"), ("sunday", "saturday"), ("drive", "brief")]:
    v, s = med_sol(a, b)
    var(num=nn(), topic="med", type="open", title=f"מרחק עריכה: {a} ← {b}",
        q=f'<p>הכנסה 1, מחיקה 1, החלפה 2. חשבו את {L(f"MED({a}, {b})")}.</p>', hints=["LCS קודם, ואז טבלה לבדיקה."], sol=s)
var(num=nn(), topic="med", type="open", title="לוונשטיין מול החלפה 2",
    q='<p>חשבו את המרחק בין <bdi dir="ltr">intention</bdi> ל-<bdi dir="ltr">execution</bdi> פעם כשכל פעולה עולה 1, ופעם כשהחלפה עולה 2. הסבירו את ההבדל לפי היישור.</p>',
    hints=["היישור מהשקף: d s s _ i s _ _ _ _"],
    sol='<p>היישור: <bdi dir="ltr">INTE*NTION / *EXECUTION</bdi> עם מחיקה אחת, 3 החלפות והכנסה אחת. כשהכול 1: $1+3+1=5$. כשהחלפה 2: $1+3\\cdot2+1=8$.</p>' + med_sol("intention", "execution")[1])
var(num=nn(), topic="med", type="mcq", title="סיבוכיות מרחק עריכה",
    q='<p>מה סיבוכיות הזמן של חישוב MED בתכנות דינמי לשתי מחרוזות באורך $M$ ו-$N$, ומה סיבוכיות המעקב לאחור?</p>',
    options=["$O(M+N)$ ו-$O(M\\cdot N)$", "$O(M\\cdot N)$ ו-$O(M+N)$", "$O(M\\cdot N)$ ו-$O(M\\cdot N)$", "$O(2^{M+N})$ ו-$O(M+N)$"], correct=1, hints=["כמה תאים יש בטבלה? וכמה צעדים לכל היותר במסלול חזרה?"],
    sol='<p>ממלאים $(M+1)(N+1)$ תאים, כל אחד ב-$O(1)$. במעקב לאחור כל צעד מקטין את $i$ או את $j$, ולכן לכל היותר $M+N$ צעדים. זיכרון: $O(M\\cdot N)$.</p>')

# --- n-gram
SAM = "<s> I am Sam </s> <s> Sam I am </s> <s> I do not like green eggs and ham </s>"
st = toks(SAM)
uc = Counter(st); bc = Counter(zip(st, st[1:]))
def bp(x, y): return Fr(bc[(x, y)], uc[x])
sent = "<s> I am Sam </s>".lower().split()
facs = [(f"P({y}|{x})", f"{bc[(x,y)]}/{uc[x]}", bp(x, y)) for x, y in zip(sent, sent[1:])]
ps = Fr(1)
for f in facs: ps *= f[2]
var(num=nn(), topic="ngram", type="open", title="bigram עם סימני התחלה וסוף",
    q='<p>נתון קורפוס של שלושה משפטים (עם סימני התחלה וסוף):</p><p class="corpus">&lt;s&gt; I am Sam &lt;/s&gt;<br>&lt;s&gt; Sam I am &lt;/s&gt;<br>&lt;s&gt; I do not like green eggs and ham &lt;/s&gt;</p><p>במודל bigram בלי החלקה, חשבו את $P(\\text{&lt;s&gt; I am Sam &lt;/s&gt;})$.</p>',
    hints=["$\\langle s\\rangle$ מופיע 3 פעמים, ו-I מופיעה אחריו פעמיים."],
    sol=calc("\n".join(f"{a} = {c}" for a, c, _ in facs) + f"\n\nP = {' · '.join(c for _, c, _ in facs)} = {ps} ≈ {float(ps):.4f}"))
var(num=nn(), topic="ngram", type="open", title="החלקת add-1",
    q='<p>על הביקורת מבוחן תשפ״ה (69 מילים, $|V|=53$ מילים שונות), <bdi dir="ltr">a</bdi> מופיעה 4 פעמים, <bdi dir="ltr">a superb</bdi> פעמיים, <bdi dir="ltr">superb</bdi> פעמיים ו-<bdi dir="ltr">superb story</bdi> פעם אחת. חשבו את $P(\\text{superb}\\mid\\text{a})\\cdot P(\\text{story}\\mid\\text{superb})$ בלי החלקה ועם add-1.</p>',
    hints=["add-1: מוסיפים 1 למונה ו-$|V|$ למכנה."],
    sol=f'$$\\text{{without: }}\\frac{{2}}{{4}}\\cdot\\frac{{1}}{{2}}=\\frac14\\qquad\\text{{add-1: }}\\frac{{2+1}}{{4+53}}\\cdot\\frac{{1+1}}{{2+53}}=\\frac{{3}}{{57}}\\cdot\\frac{{2}}{{55}}\\approx{3/57*2/55:.4f}$$<p>ההחלקה ״גונבת״ הרבה מסה מצירופים שכן נראו.</p>' + link("ngram.html#unk"))
var(num=nn(), topic="ngram", type="open", title="perplexity",
    q='<p>מודל A נתן למשפט בן 4 גורמים (כולל &lt;/s&gt;) הסתברות $\\tfrac{1}{256}$, ומודל B נתן לאותו משפט $\\tfrac{1}{16}$. חשבו את ה-perplexity של כל מודל. איזה מודל טוב יותר?</p>', hints=["$PP=P^{-1/n}$"],
    sol='$$PP_A=256^{1/4}=4\\qquad PP_B=16^{1/4}=2$$<p>B טוב יותר: perplexity נמוך יותר = הסתברות גבוהה יותר לטקסט אמיתי.</p>' + link("ngram.html#eval"))
var(num=nn(), topic="ngram", type="tf", title="הערכה של מודל שפה",
    q='<p>סמנו נכון או לא נכון.</p>',
    items=[("מזעור perplexity שקול למקסום ההסתברות של קבוצת הבדיקה.", True, "$PP=P(W)^{-1/n}$, פונקציה יורדת של ההסתברות."),
           ("מנרמלים את ה-perplexity באורך המשפט כדי לא להעניש משפטים ארוכים.", True, "משפט ארוך הוא מכפלה של יותר גורמים קטנים מ-1."),
           ("מודל שנותן הסתברות אחידה $1/|V|$ לכל מילה יקבל perplexity שווה ל-$|V|$.", True, "$PP=\\sqrt[n]{|V|^n}=|V|$."),
           ("הערכה פנימית (intrinsic) היא הדרך הטובה ביותר להשוות שני מודלים.", False, "הדרך הטובה ביותר היא הערכה חיצונית, במשימה אמיתית. היא יקרה ואיטית, ולכן משתמשים גם ב-perplexity."),
           ("אם מילה בקבוצת הבדיקה קיבלה הסתברות 0, ה-perplexity יהיה 0.", False, "הוא יהיה אינסופי (חלוקה ב-0). לכן צריך החלקה.")],
    sol=link("ngram.html#eval"))
var(num=nn(), topic="ngram", type="open", title="add-1 מול add-k",
    q='<p>$C(\\text{denied the})=7$, $C(\\text{denied the suggestion})=0$, $C(\\text{denied the statements})=3$, $|V|=1{,}000$. חשבו את $P(\\text{suggestion}\\mid\\text{denied the})$ ואת $P(\\text{statements}\\mid\\text{denied the})$ בלי החלקה, עם add-1 ועם add-0.1.</p>', hints=["add-k: $\\frac{C+k}{C(w_{i-1})+k|V|}$"],
    sol=calc(f"                 suggestion            statements\nno smoothing     0/7 = 0               3/7 ≈ {3/7:.3f}\nadd-1            1/1007 ≈ {1/1007:.5f}     4/1007 ≈ {4/1007:.4f}\nadd-0.1          0.1/107 ≈ {0.1/107:.5f}    3.1/107 ≈ {3.1/107:.4f}") + '<p>add-1 מוריד את <bdi dir="ltr">statements</bdi> מ-0.43 ל-0.004, כי $|V|$ גדול בהרבה מ-7. עם $k$ קטן הפגיעה קטנה בהרבה.</p>')

# --- NB
var(num=nn(), topic="nb", type="open", title="סיווג Naive Bayes עם add-1",
    q='<p>אימון:</p><div class="tbl"><table class="mtx"><tr><th>class</th><th>text</th></tr><tr><td>pos</td><td>great acting great story</td></tr><tr><td>pos</td><td>loved it</td></tr><tr><td>neg</td><td>boring story</td></tr></table></div><p>סווגו את <bdi dir="ltr">great story</bdi> עם החלקת add-1.</p>',
    hints=["$|V|$ = כל המילים השונות באימון. מספר המילים בכל מחלקה: 6 ו-2."],
    sol=f'<p>$P(\\text{{pos}})=\\tfrac23$, $P(\\text{{neg}})=\\tfrac13$, $|V|=6$ (<bdi dir="ltr">great, acting, story, loved, it, boring</bdi>).</p>' + calc(f"pos: 2/3 · (2+1)/(6+6) · (1+1)/(6+6) = 2/3 · 3/12 · 2/12 = {2/3*3/12*2/12:.4f}\nneg: 1/3 · (0+1)/(2+6) · (1+1)/(2+6) = 1/3 · 1/8  · 2/8  = {1/3*1/8*2/8:.4f}") + '<p>הסיווג: <b>pos</b>.</p>' + link("nb.html#example", "מחשבון Naive Bayes"))
var(num=nn(), topic="nb", type="open", title="Naive Bayes: הדוגמה מהשקפים",
    q='<p>אימון: neg: <bdi dir="ltr">just plain boring</bdi> · <bdi dir="ltr">no surprises and very few laughs</bdi> · <bdi dir="ltr">entirely predictable and lacks energy</bdi>. pos: <bdi dir="ltr">the most fun film of the summer</bdi> · <bdi dir="ltr">very powerful</bdi>. סווגו את <bdi dir="ltr">predictable with no fun</bdi> עם add-1 (משמיטים מילים שלא באימון).</p>',
    hints=["14 מילים ב-neg, 9 ב-pos, $|V|=20$."],
    sol=calc(f"P(neg)=3/5=0.6   P(pos)=2/5=0.4   |V|=20   ('with' לא באימון → מושמטת)\nneg: 0.6 · (1+1)/34 · (1+1)/34 · (0+1)/34 = 0.6 · 4/34³ ≈ {0.6*4/34**3:.6f}\npos: 0.4 · (0+1)/29 · (0+1)/29 · (1+1)/29 = 0.4 · 2/29³ ≈ {0.4*2/29**3:.6f}") + '<p>הסיווג: <b>שלילי</b>.</p>' + link("nb.html#example", "מחשבון Naive Bayes"))
var(num=nn(), topic="nb", type="tf", title="Naive Bayes",
    q='<p>סמנו נכון או לא נכון.</p>',
    items=[("Naive Bayes הוא מודל גנרטיבי.", True, "הוא ממדל את $P(d\\mid c)P(c)$, איך כל מחלקה ״מייצרת״ טקסט."),
           ("בלי החלקה, מילה בבדיקה שלא הופיעה במחלקה מסוימת באימון מאפסת את הציון של המחלקה.", True, "כל המכפלה מתאפסת."),
           ("כדי לסווג צריך לחשב את $P(d)$.", False, "הוא זהה לכל המחלקות, ולכן לא משפיע על ה-argmax."),
           ("Naive Bayes מתחשב בסדר המילים במסמך.", False, "bag of words: הסדר לא נשמר."),
           ("אם הנחת אי-התלות מתקיימת, Naive Bayes אופטימלי.", True, "כך נאמר בשקף ״not so naive״."),
           ("עבודה בלוג משנה את המחלקה שנבחרת.", False, "log פונקציה עולה, וה-argmax נשמר. הלוג רק מונע underflow.")],
    sol=link("nb.html"))

# --- vectors & evaluation
var(num=nn(), topic="vectors", type="open", title="חישוב TF-IDF",
    q='<p>באוסף של 10,000 מסמכים, המילה <bdi dir="ltr">neural</bdi> מופיעה ב-100 מסמכים. במסמך d היא מופיעה 9 פעמים. חשבו TF-IDF עם $TF=\\log_{10}(\\text{count}+1)$ ועם $IDF=\\log_{10}(N/DF)$. ומה ה-TF-IDF של <bdi dir="ltr">the</bdi> שמופיעה בכל המסמכים, 40 פעמים ב-d?</p>', hints=["$\\log_{10}10=1$, $\\log_{10}100=2$"],
    sol='$$\\text{neural: }\\log(9+1)\\cdot\\log\\frac{10{,}000}{100}=1\\cdot2=2\\qquad\\text{the: }\\log41\\cdot\\log1=1.61\\cdot0=0$$' + link("vectors.html#tfidf"))
var(num=nn(), topic="vectors", type="open", title="confusion לשתי מחלקות",
    q='<p>מסנן ספאם: מתוך 50 מיילי ספאם, 40 זוהו כספאם ו-10 כרגילים. מתוך 950 מיילים רגילים, 5 זוהו כספאם. חשבו accuracy, ו-precision, recall ו-F1 של המחלקה spam.</p>', hints=["TP = ספאם שזוהה כספאם. FP = רגיל שזוהה כספאם."],
    sol=calc(f"TP=40  FN=10  FP=5  TN=945\naccuracy  = (40+945)/1000 = 0.985\nprecision = 40/(40+5)    = {40/45:.3f}\nrecall    = 40/(40+10)   = 0.800\nF1        = 2·P·R/(P+R)  = {2*(40/45)*0.8/((40/45)+0.8):.3f}") + '<p>ה-accuracy גבוה בגלל חוסר איזון: מסווג שתמיד אומר ״רגיל״ היה מקבל 0.95.</p>')
CM2 = [[30, 5, 5], [10, 40, 10], [0, 5, 45]]
tot2 = sum(map(sum, CM2))
lines = [f"total = {tot2}"]
for k, c in enumerate("XYZ"):
    col = sum(CM2[i][k] for i in range(3)); row = sum(CM2[k])
    lines.append(f"{c}: precision = {CM2[k][k]}/{col} = {CM2[k][k]/col:.3f}   recall = {CM2[k][k]}/{row} = {CM2[k][k]/row:.3f}")
lines.append(f"accuracy = (30+40+45)/{tot2} = 115/{tot2} = {115/tot2:.3f}")
var(num=nn(), topic="vectors", type="open", title="confusion לשלוש מחלקות (מספרים חדשים)",
    q='<div class="tbl"><table class="mtx"><tr><th></th><th>predicted X</th><th>predicted Y</th><th>predicted Z</th></tr>' + ''.join(f'<tr><th>actual {"XYZ"[i]}</th>' + ''.join(f'<td>{v}</td>' for v in r) + '</tr>' for i, r in enumerate(CM2)) + '</table></div><p>חשבו את מספר הדוגמאות, precision ו-recall לכל מחלקה, ו-accuracy.</p>',
    hints=["precision: אלכסון חלקי עמודה. recall: אלכסון חלקי שורה."], sol=calc("\n".join(lines)))
var(num=nn(), topic="vectors", type="open", title="דמיון קוסינוס",
    q='<p>$v=(1,2,0)$, $w=(2,1,1)$. חשבו מכפלה פנימית וקוסינוס.</p>', hints=["$\\cos=\\frac{v\\cdot w}{\\lVert v\\rVert\\lVert w\\rVert}$"],
    sol=f'$$v\\cdot w=2+2+0=4\\qquad\\lVert v\\rVert=\\sqrt5\\qquad\\lVert w\\rVert=\\sqrt6\\qquad\\cos=\\frac{{4}}{{\\sqrt{{30}}}}\\approx{4/30**.5:.3f}$$')
var(num=nn(), topic="vectors", type="open", title="χ² לבחירת מאפיינים",
    q='<p>500 מילים בביקורות חיוביות ו-500 בשליליות. המילה <bdi dir="ltr">noisy</bdi> מופיעה 6 פעמים בחיוביות ו-34 בשליליות. חשבו את ציון $\\chi^2$ כמו בשקף (ארבעה תאים).</p>', hints=["אם אין קשר, 40 המופעים היו מתחלקים 20–20."],
    sol=calc(f"O: noisy 6 / 34, rest 494 / 466\nE: noisy 20 / 20, rest 480 / 480\nχ² = (6−20)²/20 + (34−20)²/20 + (494−480)²/480 + (466−480)²/480\n   = 9.8 + 9.8 + {196/480:.3f} + {196/480:.3f} = {9.8*2+2*196/480:.2f}"))
var(num=nn(), topic="vectors", type="tf", title="ייצוג מסמכים",
    q='<p>סמנו נכון או לא נכון.</p>',
    items=[("ערכי קוסינוס בין שני וקטורי TF-IDF נעים בין 0 ל-1.", True, "כל הערכים אי-שליליים."),
           ("מילה עם IDF גבוה היא מילה שמופיעה בהרבה מסמכים.", False, "הפוך: IDF גבוה = מילה נדירה באוסף."),
           ("בחירת מאפיינים (feature selection) יוצרת מאפיינים חדשים ומופשטים, כמו PCA.", False, "זה חילוץ מאפיינים. בחירה משאירה תת-קבוצה של המקוריים, ולכן קל לפרש."),
           ("מכפלה פנימית (בלי נרמול) מושפעת מאורך המסמכים.", True, "לכן מעדיפים קוסינוס."),
           ("וקטורי term-document הם בדרך כלל ארוכים ודלילים.", True, "באורך $|V|$, ורוב הערכים 0.")],
    sol=link("vectors.html"))

# --- POS / HMM
var(num=nn(), topic="pos", type="open", title="שרשרת מרקוב",
    q='<p>שרשרת מרקוב עם שלושה מצבים. התפלגות התחלתית: HOT 0.1, WARM 0.7, COLD 0.2. מעברים: HOT→HOT 0.6, HOT→WARM 0.3, HOT→COLD 0.1, WARM→HOT 0.3, WARM→WARM 0.6, WARM→COLD 0.1, COLD→HOT 0.1, COLD→WARM 0.1, COLD→COLD 0.8. חשבו את ההסתברות של <bdi dir="ltr">COLD COLD COLD COLD</bdi> ושל <bdi dir="ltr">WARM WARM HOT COLD</bdi>.</p>', hints=["π של המצב הראשון, כפול כל מעבר."],
    sol=calc(f"COLD COLD COLD COLD = 0.2 · 0.8 · 0.8 · 0.8 = {0.2*0.8**3:.4f}\nWARM WARM HOT COLD  = 0.7 · 0.6 · 0.3 · 0.1 = {0.7*0.6*0.3*0.1:.4f}") + link("pos.html#markov"))
var(num=nn(), topic="pos", type="open", title="מטריצות מעבר ופליטה מקורפוס מתויג",
    q='<p>קורפוס מתויג:</p><p class="corpus">&lt;s&gt; the/DET dog/NOUN runs/VERB &lt;/s&gt;<br>&lt;s&gt; the/DET cat/NOUN sleeps/VERB &lt;/s&gt;<br>&lt;s&gt; dogs/NOUN run/VERB &lt;/s&gt;</p><p>חשבו: $\\pi(\\text{DET})$, $P(\\text{NOUN}\\mid\\text{DET})$, $P(\\text{VERB}\\mid\\text{NOUN})$, $P(\\text{dog}\\mid\\text{NOUN})$, ו-$P(\\text{dog}\\mid\\text{NOUN})$ עם add-1 ($|V|=8$).</p>', hints=["NOUN מופיע 3 פעמים."],
    sol=calc("π(DET)        = 2/3   (שני משפטים מתוך שלושה מתחילים ב-DET)\nP(NOUN|DET)   = C(DET,NOUN)/C(DET)  = 2/2 = 1\nP(VERB|NOUN)  = C(NOUN,VERB)/C(NOUN) = 3/3 = 1\nP(dog|NOUN)   = C(NOUN,dog)/C(NOUN)  = 1/3\nadd-1:        (1+1)/(3+8) = 2/11 ≈ 0.182") + '<p class="small">dog ו-dogs הן מילים שונות (בלי למטיזציה). $|V|$: the, dog, runs, cat, sleeps, dogs, run, ועוד אחת אם סופרים את &lt;/s&gt;. כאן נתון $|V|=8$.</p>' + link("pos.html#matrices"))
var(num=nn(), topic="pos", type="open", title="Viterbi קצר",
    q='<p>תגיות NOUN, AUX, VERB, DET. $\\pi$: NOUN 0.5, AUX 0.1, VERB 0.1, DET 0.3. מעברים מ-DET: ל-NOUN 0.8, ל-AUX 0.05, ל-VERB 0.1, ל-DET 0.05. פליטות: the: רק DET (0.7). bill: NOUN 0.2, VERB 0.05. חשבו את טבלאות C ו-D למשפט <bdi dir="ltr">the bill</bdi> ואת התיוג.</p>', hints=["בעמודה הראשונה רק DET לא 0."],
    sol=calc(f"the:  C(DET) = π(DET)·B(DET,the) = 0.3·0.7 = 0.21    (כל השאר 0)\nbill: C(NOUN) = 0.21 · A(DET→NOUN) · 0.2  = 0.21·0.8·0.2  = {0.21*0.8*0.2:.4f}   D = DET\n      C(VERB) = 0.21 · A(DET→VERB) · 0.05 = 0.21·0.1·0.05 = {0.21*0.1*0.05:.5f}  D = DET\n      C(AUX) = C(DET) = 0\nמקסימום בעמודה האחרונה: NOUN  →  the/DET bill/NOUN") + link("pos.html#viterbi", "Viterbi שלב אחרי שלב"))
var(num=nn(), topic="pos", type="tf", title="תיוג חלקי דיבר ו-HMM",
    q='<p>סמנו נכון או לא נכון.</p>',
    items=[("רוב ה-types בקורפוס עמומים (יש להם יותר מתגית אחת).", False, "רק כ-14%–15% מה-types עמומים, אבל הם נפוצים, ולכן 55%–67% מה-tokens עמומים."),
           ("baseline שנותן לכל מילה את התגית הנפוצה שלה מגיע לכ-90% דיוק.", True, "כך בשקף. מתייגים טובים מגיעים לכ-98%."),
           ("ב-HMM לתיוג, המילים הן המצבים המוסתרים.", False, "התגיות מוסתרות, והמילים נצפות."),
           ("ב-HMM מניחים שכל מילה תלויה רק בתגית שלה.", True, "זו הנחה (1), ויחד איתה הנחת מרקוב על התגיות."),
           ("Viterbi בודק את כל רצפי התגיות האפשריים.", False, "הוא תכנות דינמי: $O(m|T|^2)$ ולא $|T|^m$."),
           ("PROPN ו-NOUN שייכות למחלקה פתוחה, ו-DET למחלקה סגורה.", True, "מחלקה פתוחה מקבלת מילים חדשות.")],
    sol=link("pos.html"))

# --- semantics
var(num=nn(), topic="semantics", type="tf", title="word2vec",
    q='<p>סמנו נכון או לא נכון.</p>',
    items=[("ב-skip-gram, בהינתן מילה מרכזית, מנבאים את מילות ההקשר שלה.", True, "CBOW הוא הכיוון ההפוך."),
           ("עם חלון קטן, השכנים הקרובים של מילה הם בעיקר מאותו שדה סמנטי (למשל Hogwarts ← Dumbledore).", False, "חלון קטן נותן שכנים דומים תחבירית (בתי ספר דמיוניים אחרים). חלון גדול נותן את השדה הסמנטי."),
           ("וקטורי word2vec קצרים וצפופים יותר מווקטורי co-occurrence.", True, "מאות ממדים, רובם לא 0, לעומת $|V|$ ממדים דלילים."),
           ("מטרת האימון של skip-gram היא לנבא הקשרים בדיוק מושלם.", False, "החיזוי הוא רק אמצעי: המטרה היא ה-embeddings."),
           ("embeddings מאומנים על Google News עלולים להכיל סטריאוטיפים מגדריים.", True, "<bdi dir=\"ltr\">doctor − he + she = nurse</bdi>.")],
    sol=link("semantics.html"))
o, e, s_ = sm([1, 2, 3])
var(num=nn(), topic="semantics", type="open", title="softmax",
    q='<p>חשבו softmax של $[1,2,3]$.</p>', hints=["$e\\approx2.718$"],
    sol=calc(f"e^1 = {e[0]:.3f}   e^2 = {e[1]:.3f}   e^3 = {e[2]:.3f}   Σ = {s_:.3f}\nsoftmax = [{o[0]:.3f}, {o[1]:.3f}, {o[2]:.3f}]") + '<p>זהה ל-softmax של $[0,1,2]$: הוספת קבוע לכל הערכים לא משנה את התוצאה.</p>')
var(num=nn(), topic="semantics", type="open", title="ממדים ב-skip-gram",
    q='<p>ב-skip-gram עם $|V|=10{,}000$ ו-$N=300$: מה הממדים של $x$, $h$, $W_{in}$, $W_{out}$ ו-$y_{pred}$, וכמה פרמטרים יש?</p>', hints=["$h=W_{in}^Tx$"],
    sol='<p>$x\\in\\mathbb{R}^{10{,}000}$ (one-hot), $h\\in\\mathbb{R}^{300}$, $W_{in}$: $10{,}000\\times300$, $W_{out}$: $300\\times10{,}000$, $y_{pred}\\in\\mathbb{R}^{10{,}000}$. פרמטרים: $2\\cdot10{,}000\\cdot300=6{,}000{,}000$ ($\\theta$ בגודל $2V\\times N$).</p>' + link("semantics.html#w2v"))
var(num=nn(), topic="semantics", type="open", title="ניטרול הטיה",
    q='<p>$v=(3,4)$ וכיוון המגדר $g=(1,0)$ (וקטור יחידה). חשבו את $v_{new}=v-(v\\cdot g)g$, והסבירו מה השתנה.</p>', hints=["$v\\cdot g$ הוא אורך ההיטל על $g$."],
    sol='$$v\\cdot g=3\\qquad v_{new}=(3,4)-3\\cdot(1,0)=(0,4)$$<p>הרכיב בכיוון המגדר התאפס, והרכיב המאונך (המשמעות האחרת) נשאר.</p>' + link("semantics.html#bias"))

# --- parsing
var(num=nn(), topic="parsing", type="open", title="CKY",
    q='<p>דקדוק: <bdi dir="ltr">S → AB | XB</bdi>, <bdi dir="ltr">T → AB | XB</bdi>, <bdi dir="ltr">X → AT</bdi>, <bdi dir="ltr">A → a</bdi>, <bdi dir="ltr">B → b</bdi>. הריצו CKY על <bdi dir="ltr">aabb</bdi> ועל <bdi dir="ltr">abab</bdi>. אילו מתקבלות?</p>', hints=["התחילו מאורך 1, אחר כך כל תת-מחרוזת באורך 2."],
    sol=calc("aabb:\n L1: A A B B\n L2: aa: —   ab: S,T   bb: —\n L3: aab: X (A + T)   abb: —\n L4: aabb: S,T (X + B)      → מתקבלת\nabab:\n L1: A B A B\n L2: ab: S,T   ba: —   ab: S,T\n L3: aba: —   bab: —\n L4: abab: —                → נדחית") + '<p>השפה היא $a^nb^n$.</p>' + link("parsing.html#cky", "מחשבון CKY"))
p1 = 1*.2*.7*.7*.4*.01*1*1*.2; p2 = 1*.2*.3*.7*1*1*.01*.7*.2
var(num=nn(), topic="parsing", type="open", title="PCFG",
    q='<p>חוקים: S→NP VP 1.0, PP→P NP 1.0, VP→V NP 0.7, VP→VP PP 0.3, NP→NP PP 0.4, P→with 1.0, V→saw 0.7, NP→astronomers 0.2, NP→telescope 0.2, NP→stars 0.01. חשבו את ההסתברות של שני העצים של <bdi dir="ltr">astronomers saw stars with telescope</bdi>. מה PCFG יבחר, וזה נכון?</p>', hints=["העצים שונים רק בחוק אחד."],
    sol=calc(f"T1 (PP → NP): 1·0.2·0.7·0.7·0.4·0.01·1·1·0.2 = {p1:.7f}\nT2 (PP → VP): 1·0.2·0.3·0.7·1·1·0.01·0.7·0.2 = {p2:.7f}") + '<p>PCFG בוחר T1 (״כוכבים עם טלסקופ״), שגוי. היחס תלוי רק ב-0.4 מול 0.3: PCFG לא רגיש למילים.</p>' + link("parsing.html#ambig"))
var(num=nn(), topic="parsing", type="open", title="הערכה בסוגריים",
    q='<p>עץ זהב: S(1:6), NP(1:2), VP(3:6), NP(4:6). מועמד: S(1:6), NP(1:2), VP(3:4), NP(5:6), VP(3:6). חשבו precision, recall ו-F1.</p>', hints=["כמה סוגריים משותפים?"],
    sol=f'<p>משותפים: S(1:6), NP(1:2), VP(3:6) = 3.</p>$$P=\\frac35=0.6\\qquad R=\\frac34=0.75\\qquad F_1=\\frac{{2\\cdot0.6\\cdot0.75}}{{1.35}}\\approx{2*.6*.75/1.35:.3f}$$' + link("parsing.html#eval"))
var(num=nn(), topic="parsing", type="open", title="המרה ל-CNF",
    q='<p>המירו ל-CNF: <bdi dir="ltr">S → Aux NP VP</bdi>, <bdi dir="ltr">NP → Det Adj Noun</bdi>, <bdi dir="ltr">VP → Verb</bdi>, <bdi dir="ltr">Verb → fly</bdi>.</p>', hints=["חוק ארוך מפצלים עם משתנה חדש. חוק יחידה מחליפים."],
    sol=calc("S  → Aux X1        X1 → NP VP\nNP → Det X2        X2 → Adj Noun\nVP → fly") + link("parsing.html#cfg"))
var(num=nn(), topic="parsing", type="multi", title="תחביר ודקדוקים",
    q='<p>סמנו את כל הנכונות:</p>',
    options=["ב-CNF כל חוק הוא $A\\to BC$ או $A\\to a$", "PCFG פותר לגמרי את בעיית העמימות התחבירית", "בדקדוק הסתברותי, ההסתברויות של כל החוקים של משתנה מסתכמות ל-1", "Yoda מדבר בסדר OSV, שהוא ברירת המחדל ברוב שפות העולם", "מרכיב הוא קבוצת מילים שמתנהגת כיחידה אחת"],
    correct=[0, 2, 4], hints=["כמה שפות בעולם הן OSV?"],
    sol='<p>(ב) לא: PCFG לא רגיש למילים. (ד) לא: OSV הוא ברירת המחדל בפחות מ-1% מהשפות (SOV 45%, SVO 42%).</p>' + link("parsing.html"))

# --- neural
o05, _, _ = sm([2, 0, 0], 0.5); o10, _, _ = sm([2, 0, 0], 10)
var(num=nn(), topic="neural", type="open", title="טמפרטורה",
    q='<p>וקטור $[2,0,0]$ לפני softmax. מה ההסתברות של המילה הראשונה עם $\\theta=0.5$ ועם $\\theta=10$?</p>', hints=["מחלקים קודם בטמפרטורה."],
    sol=f'<p>$\\theta=0.5$: $[4,0,0]$, $\\frac{{e^4}}{{e^4+2}}\\approx{o05[0]:.3f}$. $\\theta=10$: $[0.2,0,0]$, $\\frac{{e^{{0.2}}}}{{e^{{0.2}}+2}}\\approx{o10[0]:.3f}$. כשהטמפרטורה עולה, ההתפלגות מתקרבת לאחידה ($\\tfrac13$).</p>' + link("neural.html#temp"))
var(num=nn(), topic="neural", type="mcq", title="cross-entropy עם 4 מחלקות",
    q='<p>מסווג עם 4 מחלקות נתן למחלקה הנכונה הסתברות 0.25 ולכל השאר 0.25. מה ה-cross-entropy (לוג טבעי)?</p>',
    options=["$-\\ln4\\approx-1.386$", "$\\ln4\\approx1.386$", "$0.25$", "$4\\cdot\\ln4$"], correct=1, hints=["$-\\ln0.25=\\ln4$"],
    sol='<p>$L=-\\ln0.25=\\ln4\\approx1.386$. זה גם הלוג של ה-perplexity של מודל אחיד על 4 אפשרויות.</p>')

# ---------- bank ----------
TOPICS = [("intro", "מבוא ויסודות הסתברות", 1, "intro.html"), ("text", "טקסט, טוקנים וחוקי השפה", 2, "text.html"), ("med", "מרחק עריכה מינימלי", 3, "med.html"),
          ("ngram", "מודלי שפה n-gram", 4, "ngram.html"), ("nb", "סיווג טקסטים ו-Naive Bayes", 5, "nb.html"), ("vectors", "ייצוג מסמכים, TF-IDF והערכה", 6, "vectors.html"),
          ("pos", "תיוג חלקי דיבר ו-HMM", 7, "pos.html"), ("semantics", "סמנטיקה וקטורית ו-word2vec", 8, "semantics.html"), ("parsing", "ניתוח תחבירי", 9, "parsing.html"),
          ("neural", "מודלי שפה מבוססי רשתות", 10, "neural.html")]
EXAMS = [("26A", "תשפ״ו (29.12.2025)"), ("25A", "תשפ״ה (7.1.2025)"), ("VAR", "שאלות נוספות בסגנון הבוחן")]
LET = "אבגדהוזח"
# what to study for each question: (page#anchor, section name, what you need from it)
MEDL = [("med.html#dp", "פרק 3, חישוב בתכנות דינמי", "למלא טבלת מרחק עריכה: אתחול, נוסחת הנסיגה עם מחיר החלפה 2"),
        ("med.html#trick", "פרק 3, קיצור דרך", "לבדוק את התוצאה עם M + N − 2·LCS")]
LEARN = {
 "25A-1": [("text.html#zipf", "פרק 2, חוק Zipf", "הצורה f(r) = a/r, ש-k = 1 בכל השפות, ומה קורה ליחס בין שתי דרגות")],
 "25A-2": MEDL, "26A-2": MEDL,
 "25A-3": [("ngram.html#ngrams", "פרק 4, הסתברויות מספירות", "לחשב P(w₂|w₁) = C(w₁w₂)/C(w₁)"), ("ngram.html#chain", "פרק 4, כלל השרשרת", "להכפיל את הגורמים לפי הנחת מרקוב")],
 "25A-4": [("vectors.html#tfidf", "פרק 6, TF-IDF", "מה מודדים TF ו-IDF, ולמה IDF של מילה שמופיעה בכל המסמכים הוא 0")],
 "25A-5": [("nb.html#nb", "פרק 5, הגזירה", "את ההנחה של אי-תלות בין המילים"), ("nb.html#naive", "פרק 5, לא כל כך נאיבי", "דוגמאות שבהן הקשר בין מילים הופך את המשמעות")],
 "26A-4": [("nb.html#nb", "פרק 5, הגזירה", "את ההנחה של אי-תלות בין המילים"), ("nb.html#naive", "פרק 5, לא כל כך נאיבי", "דוגמאות שבהן הקשר בין מילים הופך את המשמעות")],
 "25A-6": [("vectors.html#eval", "פרק 6, הערכת מסווג", "precision מחלקים בסכום העמודה, recall בסכום השורה, accuracy באלכסון")],
 "25A-7": [("pos.html#hmm", "פרק 7, Hidden Markov Model", "את שלושת סוגי ההסתברויות: התחלה π, מעבר a, פליטה b")],
 "25A-8": [("vectors.html#sim", "פרק 6, דמיון בין וקטורים", "למה קוסינוס = מכפלה פנימית של וקטורים מנורמלים, ולמה מכפלה רגילה לא מספיקה")],
 "25A-9": [("parsing.html#parsing", "פרק 9, ניתוח תחבירי", "לקרוא עץ: תגיות חלקי דיבר ומרכיבים"), ("parsing.html#ambig", "פרק 9, עמימות תחבירית", "איך הזזת צירוף משנה את המקום שאליו הוא מחובר בעץ")],
 "25A-10א": [("neural.html#ce", "פרק 10, cross-entropy", "שמהסכום נשאר רק האיבר של המחלקה הנכונה")],
 "25A-10ב": [("neural.html#ffnn", "פרק 10, מודל feed-forward", "למה embeddings מכלילים לרצפים שלא נראו, ולמה אין אפסים")],
 "26A-1": [("text.html#bpe", "פרק 2, BPE", "את כיוון האלגוריתם (מתווים, מיזוג של הנפוץ ביותר) ואת גודל אוצר המילים N + K")],
 "26A-3": [("ngram.html#chain", "פרק 4, הנחת מרקוב", "מה בדיוק מחשבים unigram, bigram ו-trigram"), ("ngram.html#unk", "פרק 4, n-grams שלא נראו", "מתי החלקה חשובה, ומה קורה ל-trigram כשההקשר לא נראה")],
 "26A-5": [("nb.html#challenges", "פרק 5, אתגרים", "domain shift, ולמה אורך הטקסט לא משנה את ההסתברויות"), ("vectors.html#tdm", "פרק 6, מטריצת term-document", "מה אורך וקטור של מסמך"), ("vectors.html#tfidf", "פרק 6, TF-IDF", "מה IDF מוסיף, ומה הייצוג לא שומר (סדר)")],
 "26A-6": [("semantics.html#cooc", "פרק 8, מטריצת word-word", "איך נבנים וקטורים מספירות"), ("semantics.html#w2v", "פרק 8, word2vec", "שהווקטורים נלמדים ממשימת חיזוי, בלי מטריצת ספירות")],
 "26A-7": [("semantics.html#w2v", "פרק 8, word2vec", "שדמיון נובע מהקשרים דומים, לא מהופעה משותפת")],
 "26A-8": [("parsing.html#cky", "פרק 9, אלגוריתם CKY", "כיוון הבנייה, הדרישה ל-CNF, ומה CKY לא יודע להכריע")],
 "26A-9": [("neural.html#ffnn", "פרק 10, מודל feed-forward", "מה באמת נותן את ההכללה: ייצוגים קרובים למילים דומות")],
 "26A-10": [("neural.html#temp", "פרק 10, softmax עם טמפרטורה", "לחלק את הווקטור ב-θ לפני softmax, ומה זה עושה להתפלגות")],
}
LEARN_TOPIC = {"text": [("text.html", "פרק 2", "טקסט, טוקנים וחוקי השפה")], "med": MEDL,
 "ngram": [("ngram.html", "פרק 4", "מודלי n-gram")], "nb": [("nb.html", "פרק 5", "Naive Bayes")], "vectors": [("vectors.html", "פרק 6", "ייצוג מסמכים והערכה")],
 "pos": [("pos.html", "פרק 7", "HMM ו-Viterbi")], "semantics": [("semantics.html", "פרק 8", "סמנטיקה וקטורית")], "parsing": [("parsing.html", "פרק 9", "ניתוח תחבירי")],
 "neural": [("neural.html", "פרק 10", "מודלי שפה מבוססי רשתות")]}
out = []
for q in Q:
    d = dict(id=f"{q['exam']}-{q['num']}", exam=q['exam'], num=q['num'], label=f"שאלה {q['num']}", topic=q['topic'], title=q['title'], type=q['type'])
    if q.get('points'): d['points'] = q['points']
    hints = [dict(label="רמז", html=f"<p>{h}</p>") for h in q.get('hints', [])]
    if q['type'] in ("mcq", "multi"):
        d['parts'] = [dict(q=q['q'], hints=hints, sol=q['sol'])]
        d['options'] = q['options']; d['correct'] = q['correct']
    elif q['type'] == "tf":
        d['parts'] = [dict(q=q['q'], hints=hints, sol=q.get('sol', ''))]
        d['items'] = [dict(s=s, a=a, why=w) for s, a, w in q['items']]
    else:
        if 'parts' in q:
            d['intro'] = q['q']
            d['parts'] = [dict(label=p['label'], q=p['q'], hints=[dict(label="רמז", html=f"<p>{h}</p>") for h in p.get('hints', [])], sol=p['sol']) for p in q['parts']]
        else:
            d['parts'] = [dict(q=q['q'], hints=hints, sol=q['sol'])]
    lk = LEARN.get(d['id']) or LEARN.get(d['id'][:-1]) or LEARN_TOPIC.get(q['topic'])
    if lk:
        d['learn'] = lk
        lh = dict(label="מה צריך ללמוד", html="<p>כדי לפתור את השאלה צריך:</p><ul>" + "".join(f'<li>{t} <a href="../nlpsum/{a}" target="_blank">({sec} ↗)</a></li>' for a, sec, t in lk) + "</ul>")
        d['parts'][0]['hints'] = d['parts'][0]['hints'] + [lh]
    out.append(d)
json.dump(out, open("/home/claude/build/bank_raw.json", "w"), ensure_ascii=False)
bank = dict(exams=[dict(code=c, label=l, n=sum(1 for x in out if x['exam'] == c)) for c, l in EXAMS],
            topics=[dict(key=k, label=l, ch=c, sum=f) for k, l, c, f in TOPICS], questions=out)
# ---- KaTeX at build time + bidi isolation, then bank.js ----
import subprocess, importlib.util, glob
spec = importlib.util.spec_from_file_location("wb", glob.glob("/root/.claude/skills/synced/*/hebrew-study-guide-builder/scripts/wrap_bidi.py")[0])
wb = importlib.util.module_from_spec(spec); spec.loader.exec_module(wb)
DISP = re.compile(r"\$\$(.+?)\$\$", re.S); INL = re.compile(r"(?<![\\$])\$(?!\$)(.+?)(?<!\\)\$")
strs = []
def walk(o, f):
    if isinstance(o, dict): return {k: (walk(v, f) if k not in ("id", "exam", "topic", "type", "num", "code", "key", "sum") else v) for k, v in o.items()}
    if isinstance(o, list): return [walk(v, f) for v in o]
    if isinstance(o, str): return f(o)
    return o
ex = []
def splitq(t): return re.sub(r"\$\$(.+?)\$\$", lambda mm: mm.group(0) if "\\begin" in mm.group(1) else "".join("$$" + x.strip() + "$$" for x in mm.group(1).split("\\qquad") if x.strip()), t, flags=re.S)
bank["questions"] = walk(bank["questions"], splitq)
def col(t):
    for m in DISP.finditer(t): ex.append([m.group(1), True])
    for m in INL.finditer(DISP.sub("", t)): ex.append([m.group(1), isf(m.group(1))])
    return t
walk(bank, col)
K = lambda x: json.dumps(x, ensure_ascii=False, separators=(",", ":"))
open("/tmp/kq.json", "w").write(json.dumps(ex, ensure_ascii=False))
open("/tmp/kq.js", "w").write("""const katex=require('/home/claude/build/node_modules/katex');const fs=require('fs');
const xs=JSON.parse(fs.readFileSync('/tmp/kq.json','utf8'));const out={};let bad=0;const un=t=>t.replace(/&gt;/g,'>').replace(/&lt;/g,'<').replace(/&amp;/g,'&');
for(const [t,d] of xs){try{out[JSON.stringify([t,d])]=katex.renderToString(un(t),{displayMode:d,throwOnError:true,strict:false});}catch(e){bad++;console.error('KATEX',t,e.message);}}
fs.writeFileSync('/tmp/kq_out.json',JSON.stringify(out));if(bad)process.exit(1);""")
r = subprocess.run(["node", "/tmp/kq.js"], capture_output=True, text=True)
if r.returncode: print(r.stderr); raise SystemExit(1)
R = json.load(open("/tmp/kq_out.json"))
def rend(t):
    t = DISP.sub(lambda m: '<div class="fx math">' + R[K([m.group(1), True])] + "</div>", t)
    t = re.compile(INL.pattern + r"([.,;:](?![\d]))?").sub(lambda m: ('<span class="mblk">' + R[K([m.group(1), True])] + "</span>" if isf(m.group(1)) else '<span class="ltr math">' + R[K([m.group(1), False])] + "</span>" + (m.group(2) or "")), t)
    t = wb.process_main(t); t = wb.wrap_numpct(t); t = wb.split_colons(t); t = wb.balance_parens(t); t = wb.flatten_nested(t)
    return t
bank["questions"] = walk(bank["questions"], rend)
open("/home/claude/nlpque/bank.js", "w").write("/* generated by gen_bank.py: every number in a solution is computed there */\nwindow.BANK=" + json.dumps(bank, ensure_ascii=False) + ";\n")
print(len(out), "questions", {c: sum(1 for x in out if x['exam'] == c) for c, _ in EXAMS})
