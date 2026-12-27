# ============================================================
# VeriFlow — AI report checker
# Tech : Python + Streamlit + Google Gemini Flash
# ============================================================
import base64 as _b64
import json
import re

import pymupdf as fitz
import streamlit as st
from google import genai
from fpdf import FPDF

# ── PAGE CONFIG ───────────────────────────────────────────────
st.set_page_config(
    page_title="VeriFlow — AI Report Checker",
    page_icon="✦",
    layout="wide",
    initial_sidebar_state="collapsed",
)

GEMINI_MODEL = "gemini-3.5-flash-lite"

# ── SAMPLE DATA ───────────────────────────────────────────────
SAMPLE_RULES = """\
1. The report must be at least 5 pages long.
2. The word count must be between 1500 and 3000 words.
3. The report must include the following sections (as headings): Abstract, Introduction, Methodology, Results, Conclusion, References.
4. Every diagram or figure must have a caption (Check manually).
5. Handwriting or hand-drawn diagrams are not allowed (Check manually).
6. The report must be submitted as a PDF.
""".strip()

SAMPLE_REPORT_TEXT = """\
Abstract

This paper explores the effect of varying temperature on enzyme activity.
Enzymes are biological catalysts that speed up chemical reactions in living organisms.
Understanding how temperature affects their function is critical for biochemistry.

Introduction

Enzyme activity is a fundamental topic in biology. Previous studies have shown that
most enzymes work optimally at around 37 degrees Celsius. When temperature rises
above this optimum, the enzyme begins to denature and loses its catalytic ability.
This study aims to confirm these findings using a controlled laboratory experiment.
We hypothesise that enzyme activity will peak at 37 degrees C and decline sharply above 50.

Methodology

Amylase enzyme solutions were prepared at five concentrations. Starch solutions were
mixed with each concentration at temperatures of 10, 20, 37, 50 and 70 degrees Celsius.
Reaction time was measured in seconds until the iodine indicator stopped changing colour.
Each experiment was repeated three times and the mean was recorded. Statistical analysis
was performed using a one-way ANOVA to test for significant differences across temperatures.

Conclusion

The results confirmed our hypothesis. Enzyme activity peaked at 37 degrees C, consistent
with the known human body temperature. Above 50 degrees C, activity dropped to near zero,
indicating denaturation. These findings are consistent with existing literature.

References

1. Berg, Tymoczko and Stryer (2015). Biochemistry, 8th ed. W. H. Freeman.
2. Nelson and Cox (2017). Lehninger Principles of Biochemistry, 7th ed. Macmillan.
""".strip()


# ══════════════════════════════════════════════════════════════
#  CSS
# ══════════════════════════════════════════════════════════════

# Dark palette  bg:#070D1F  card:#121D3D  h:#FFF  body:#D5DEF5  border:#34467A
# Light palette bg:#F5F7FF  card:#FFFFFF  h:#101B3D  body:#334155  border:#C8D5F0

MASTER_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Plus+Jakarta+Sans:wght@700;800;900&display=swap');

/* ── Dark-first variables ──────────────────────────────────── */
:root {
  --bg:       #070D1F;
  --bg2:      #0C1330;
  --card:     #121D3D;
  --card2:    #162040;
  --border:   #34467A;
  --text-h:   #FFFFFF;
  --text:     #D5DEF5;
  --text2:    #8FA3CC;
  --text3:    #566090;
  --indigo:   #6366F1;
  --indigo2:  #818CF8;
  --cyan:     #22D3EE;
  --mint:     #10B981;
  --coral:    #F43F5E;
  --amber:    #F59E0B;
  --pass:     #10B981;
  --fail:     #F43F5E;
  --manual:   #F59E0B;
  --pass-bg:  rgba(16,185,129,.13);
  --fail-bg:  rgba(244,63,94,.13);
  --man-bg:   rgba(245,158,11,.11);
  --sh:       0 6px 28px rgba(0,0,0,.55);
  --sh-sm:    0 2px 10px rgba(0,0,0,.35);
  --hi:       inset 0 1px 0 rgba(255,255,255,.07);
  --inp-bg:   #0C1330;
  --inp-ph:   #566090;
  --btn-sec:  #1E2D55;
  --btn-sec-t:#D5DEF5;
}

/* ── Reset / shell ─────────────────────────────────────────── */
*,*::before,*::after { box-sizing:border-box; }
html,body { scroll-behavior:smooth; }
.stApp {
  background: var(--bg) !important;
  font-family: 'Inter', sans-serif !important;
  color: var(--text) !important;
  min-height: 100vh;
}
.block-container { max-width:1180px !important; padding:0 1.5rem 3rem !important; }
#MainMenu,footer,header { visibility:hidden; }

/* ── Animated mesh orbs ────────────────────────────────────── */
@keyframes orb1{0%,100%{transform:translate(0,0)}50%{transform:translate(60px,-40px)}}
@keyframes orb2{0%,100%{transform:translate(0,0)}50%{transform:translate(-50px,60px)}}
@keyframes orb3{0%,100%{transform:translate(0,0)}50%{transform:translate(40px,50px)}}
.vf-mesh{position:fixed;inset:0;z-index:0;pointer-events:none;overflow:hidden;}
.vf-orb{position:absolute;border-radius:50%;filter:blur(80px);mix-blend-mode:screen;}
.vf-orb-1{width:600px;height:600px;background:radial-gradient(circle,rgba(99,102,241,.22) 0%,transparent 70%);top:-150px;left:-100px;animation:orb1 18s ease-in-out infinite;}
.vf-orb-2{width:500px;height:500px;background:radial-gradient(circle,rgba(34,211,238,.18) 0%,transparent 70%);top:40%;right:-100px;animation:orb2 22s ease-in-out infinite;}
.vf-orb-3{width:450px;height:450px;background:radial-gradient(circle,rgba(16,185,129,.14) 0%,transparent 70%);bottom:-100px;left:30%;animation:orb3 26s ease-in-out infinite;}
.vf-grid{position:absolute;inset:0;background-image:linear-gradient(rgba(99,102,241,.04) 1px,transparent 1px),linear-gradient(90deg,rgba(99,102,241,.04) 1px,transparent 1px);background-size:48px 48px;}

/* ── Keyframes ─────────────────────────────────────────────── */
@keyframes float  {0%,100%{transform:translateY(0)}50%{transform:translateY(-12px)}}
@keyframes fadeUp {from{opacity:0;transform:translateY(20px)}to{opacity:1;transform:translateY(0)}}
@keyframes pulse  {0%,100%{opacity:.6}50%{opacity:1}}
@keyframes bounce {0%,100%{transform:translateY(0)}40%{transform:translateY(-6px)}60%{transform:translateY(-3px)}}
@keyframes countUp{from{opacity:0;transform:scale(.8)}to{opacity:1;transform:scale(1)}}
@keyframes ring   {0%{stroke-dashoffset:var(--rf,339)}100%{stroke-dashoffset:var(--ro,0)}}
@keyframes burst  {0%{transform:scale(1) rotate(0deg);opacity:1}100%{transform:scale(2.8) rotate(25deg);opacity:0}}
@media(prefers-reduced-motion:reduce){*,*::before,*::after{animation-duration:.01ms !important;animation-iteration-count:1 !important;transition-duration:.01ms !important;}}

/* ── Navbar ────────────────────────────────────────────────── */
.vf-nav{display:flex;align-items:center;gap:.9rem;padding:1.1rem 0 .7rem;position:relative;z-index:10;}
.vf-logo-wrap{display:flex;align-items:center;gap:.6rem;}
.vf-logo-text{
  font-family:'Plus Jakarta Sans',sans-serif;font-size:1.35rem;font-weight:900;
  background:linear-gradient(135deg,#818CF8,#22D3EE);
  -webkit-background-clip:text;-webkit-text-fill-color:transparent;background-clip:text;
}
.vf-nav-badge{
  font-size:.66rem;font-weight:700;letter-spacing:.07em;text-transform:uppercase;
  color:var(--cyan);background:rgba(34,211,238,.12);border:1px solid rgba(34,211,238,.25);
  border-radius:50px;padding:.14rem .6rem;animation:pulse 3s ease-in-out infinite;
}
.vf-nav-spacer{flex:1;}
/* Theme toggle — styled via st-key-theme_btn */
.st-key-theme_btn > div > button {
  background: var(--btn-sec) !important;
  color: var(--btn-sec-t) !important;
  border: 1px solid var(--border) !important;
  font-size: .82rem !important;
  padding: .3rem 1rem !important;
}

/* ── Hero ──────────────────────────────────────────────────── */
.vf-hero{
  position:relative;z-index:1;border-radius:24px;overflow:hidden;margin-bottom:1.8rem;
  background:linear-gradient(135deg,#080F28 0%,#0F1E50 40%,#0A2545 70%,#060D22 100%);
  box-shadow:0 0 0 1px rgba(99,102,241,.2),0 28px 70px rgba(0,0,0,.7);
}
.vf-hero-bg{position:absolute;inset:0;pointer-events:none;overflow:hidden;}
.vf-hero-pt{position:absolute;border-radius:50%;background:rgba(99,102,241,.55);animation:float var(--d,6s) ease-in-out infinite;}
.vf-hero-ln{position:absolute;height:1px;opacity:.14;background:linear-gradient(90deg,transparent,#22D3EE,transparent);}
.vf-hero-inner{display:flex;align-items:center;gap:2.5rem;padding:3rem 2.8rem 2.6rem;flex-wrap:wrap;}
.vf-hero-left{flex:1;min-width:260px;}
.vf-eyebrow{
  font-size:.7rem;font-weight:700;letter-spacing:.15em;text-transform:uppercase;
  color:var(--cyan);margin-bottom:.8rem;display:flex;align-items:center;gap:.5rem;
}
.vf-eyebrow::before{content:'';display:inline-block;width:22px;height:2px;background:var(--cyan);border-radius:1px;}
.vf-h1{
  font-family:'Plus Jakarta Sans',sans-serif;font-size:clamp(2rem,4vw,3.2rem);
  font-weight:900;line-height:1.1;color:#fff;margin:0 0 .9rem;
}
.vf-h1 .accent{background:linear-gradient(135deg,#818CF8,#22D3EE);-webkit-background-clip:text;-webkit-text-fill-color:transparent;background-clip:text;}
.vf-sub{font-size:1rem;color:rgba(255,255,255,.65);line-height:1.65;margin:0 0 1.6rem;max-width:460px;}
.vf-pills{display:flex;gap:.5rem;flex-wrap:nowrap;margin-bottom:1.4rem;}
.vf-pill{
  font-size:.74rem;font-weight:600;color:rgba(255,255,255,.8);
  background:rgba(255,255,255,.07);border:1px solid rgba(255,255,255,.12);
  border-radius:50px;padding:.28rem .8rem;white-space:nowrap;
}
.vf-hero-right{flex-shrink:0;width:240px;position:relative;animation:float 5s ease-in-out infinite;}
.vf-hero-right img{width:100%;display:block;}
.vf-bfloat{
  position:absolute;font-size:.67rem;font-weight:800;letter-spacing:.05em;
  border-radius:50px;padding:.26rem .7rem;color:#fff;white-space:nowrap;
  box-shadow:0 4px 14px rgba(0,0,0,.4);
}
.vf-bfloat.p{background:linear-gradient(135deg,#059669,#10B981);top:8%;right:-8%;animation:float 4s ease-in-out infinite;}
.vf-bfloat.f{background:linear-gradient(135deg,#E11D48,#F43F5E);top:46%;left:-10%;animation:float 5s ease-in-out infinite .8s;}
.vf-bfloat.m{background:linear-gradient(135deg,#D97706,#F59E0B);bottom:8%;right:-8%;animation:float 4.5s ease-in-out infinite 1.4s;}

/* ── Section headings ──────────────────────────────────────── */
.vf-sh{
  font-family:'Plus Jakarta Sans',sans-serif;font-size:1.4rem;font-weight:800;
  color:var(--text-h);margin:0 0 .35rem;
}
.vf-ss{font-size:.9rem;color:var(--text2);margin:0 0 1.2rem;}

/* ── How it works ──────────────────────────────────────────── */
.vf-steps{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:.9rem;margin:1rem 0;}
.vf-step{
  background:var(--card);border:1px solid var(--border);border-radius:16px;
  padding:1.2rem .9rem;text-align:center;position:relative;overflow:hidden;
  box-shadow:var(--sh-sm),var(--hi);
  transition:transform .22s cubic-bezier(.34,1.56,.64,1),box-shadow .22s,border-color .22s;
}
.vf-step::before{content:'';position:absolute;inset:0;background:linear-gradient(135deg,var(--indigo),var(--cyan));opacity:0;transition:opacity .22s;border-radius:16px;}
.vf-step:hover{transform:translateY(-5px) rotate(.4deg);border-color:rgba(99,102,241,.5);}
.vf-step:hover::before{opacity:.07;}
.vf-step:hover .vf-sn{background:var(--indigo);color:#fff;}
.vf-sn{
  display:inline-flex;align-items:center;justify-content:center;
  width:26px;height:26px;border-radius:50%;font-size:.72rem;font-weight:800;
  background:rgba(99,102,241,.15);color:var(--indigo2);border:1px solid rgba(99,102,241,.25);
  margin-bottom:.5rem;transition:background .22s,color .22s;
}
.vf-si{font-size:1.7rem;margin-bottom:.35rem;display:block;}
.vf-step-name{font-family:'Plus Jakarta Sans',sans-serif;font-size:.8rem;font-weight:800;color:var(--text-h);margin-bottom:.18rem;}
.vf-step-desc{font-size:.69rem;color:var(--text2);line-height:1.5;}

/* ── INPUT CARDS ───────────────────────────────────────────── */
/* Both cards styled by targeting the st.container key */
.st-key-rules_card > div,
.st-key-pdf_card   > div {
  background: var(--card) !important;
  border: 1.5px solid var(--border) !important;
  border-radius: 18px !important;
  padding: 1.4rem 1.5rem 1.1rem !important;
  box-shadow: var(--sh), var(--hi) !important;
  transition: border-color .2s, box-shadow .2s !important;
}
.st-key-rules_card > div:focus-within,
.st-key-pdf_card   > div:focus-within {
  border-color: rgba(99,102,241,.55) !important;
  box-shadow: var(--sh), var(--hi), 0 0 0 3px rgba(99,102,241,.12) !important;
}
/* Card header elements */
.ic-head{margin-bottom:.6rem;}
.ic-num{
  display:inline-flex;align-items:center;justify-content:center;
  width:22px;height:22px;border-radius:50%;font-size:.7rem;font-weight:800;
  background:var(--indigo);color:#fff;margin-right:.45rem;vertical-align:middle;
}
.ic-title{
  font-family:'Plus Jakarta Sans',sans-serif;font-size:.95rem;font-weight:800;
  color:var(--text-h);vertical-align:middle;
}
.ic-hint{font-size:.77rem;color:var(--text3);margin:.2rem 0 .7rem;}
/* Word count */
.ic-wc{font-size:.75rem;color:var(--text3);margin-top:.4rem;}
.ic-wc-val{font-weight:700;color:var(--indigo2);}
/* File status */
.ic-file-ok{
  font-size:.82rem;color:var(--mint);
  background:rgba(16,185,129,.1);border:1px solid rgba(16,185,129,.25);
  border-radius:9px;padding:.45rem .8rem;margin-top:.5rem;line-height:1.5;
}
.ic-file-meta{font-size:.72rem;color:var(--text3);margin-top:.2rem;}

/* ── Textarea ──────────────────────────────────────────────── */
.stTextArea textarea {
  background: var(--inp-bg) !important;
  color: var(--text) !important;
  border-color: var(--border) !important;
  border-radius: 10px !important;
  font-size: .93rem !important;
  font-family: 'Inter', sans-serif !important;
  resize: vertical !important;
  line-height: 1.6 !important;
}
.stTextArea textarea::placeholder { color: var(--inp-ph) !important; }
.stTextArea textarea:focus {
  border-color: var(--indigo) !important;
  box-shadow: 0 0 0 3px rgba(99,102,241,.18) !important;
  outline: none !important;
}
/* ── File uploader ─────────────────────────────────────────── */
.stFileUploader > div {
  background: var(--inp-bg) !important;
  border: 1.5px dashed var(--border) !important;
  border-radius: 12px !important;
}
.stFileUploader > div:hover { border-color: var(--indigo) !important; }
/* Upload button label */
.stFileUploader button {
  color: var(--text) !important;
  font-weight: 600 !important;
}

/* ── Buttons ───────────────────────────────────────────────── */
div.stButton > button {
  font-family: 'Plus Jakarta Sans', sans-serif !important;
  font-weight: 700 !important;
  border-radius: 50px !important;
  transition: transform .12s, box-shadow .12s !important;
  color: #fff !important;
}
div.stButton > button:hover  { transform: translateY(-2px) !important; }
div.stButton > button:active { transform: translateY(1px)  !important; }
div.stDownloadButton > button {
  font-family: 'Plus Jakarta Sans', sans-serif !important;
  font-weight: 700 !important;
  border-radius: 50px !important;
  color: #fff !important;
  transition: transform .12s !important;
}
div.stDownloadButton > button:hover { transform: translateY(-2px) !important; }

/* ── Timeline ──────────────────────────────────────────────── */
.vf-tl{display:flex;flex-direction:column;gap:.6rem;}
.vf-tl-row{display:flex;align-items:flex-start;gap:.9rem;animation:fadeUp .3s ease both;}
.vf-tl-dot{
  flex-shrink:0;width:32px;height:32px;border-radius:50%;
  display:flex;align-items:center;justify-content:center;
  font-size:.82rem;font-weight:800;color:#fff;
  box-shadow:0 2px 8px rgba(0,0,0,.3),inset 0 1px 0 rgba(255,255,255,.2);
}
.vf-tl-name{font-weight:700;font-size:.9rem;color:var(--text-h);}
.vf-tl-desc{font-size:.77rem;color:var(--text2);margin-top:.08rem;}

/* ── Dashboard metrics ─────────────────────────────────────── */
.vf-dash{display:grid;grid-template-columns:repeat(4,1fr);gap:.9rem;margin-bottom:1.4rem;}
@media(max-width:680px){.vf-dash{grid-template-columns:repeat(2,1fr);}}
.vf-metric{
  background:var(--card);border:1px solid var(--border);border-radius:18px;
  padding:1.3rem .9rem;text-align:center;
  box-shadow:var(--sh-sm),var(--hi);
  animation:fadeUp .4s ease both;position:relative;overflow:hidden;
  transition:transform .2s,box-shadow .2s;
}
.vf-metric:hover{transform:translateY(-3px);box-shadow:var(--sh),var(--hi);}
.vf-metric::after{content:'';position:absolute;bottom:0;left:0;right:0;height:3px;border-radius:0 0 18px 18px;background:var(--ac,var(--indigo));}
.vf-metric-num{font-family:'Plus Jakarta Sans',sans-serif;font-size:2.3rem;font-weight:900;line-height:1;animation:countUp .6s cubic-bezier(.34,1.56,.64,1) both;}
.vf-metric-lbl{font-size:.67rem;font-weight:700;text-transform:uppercase;letter-spacing:.07em;color:var(--text3);margin-top:.35rem;}

/* ── Score ring ────────────────────────────────────────────── */
.vf-ring-wrap{display:flex;align-items:center;justify-content:center;gap:2rem;flex-wrap:wrap;margin:1rem 0 1.4rem;}
.vf-ring-legend{display:flex;flex-direction:column;gap:.5rem;}
.vf-ring-row{display:flex;align-items:center;gap:.55rem;font-size:.87rem;font-weight:600;color:var(--text);}
.vf-ring-dot{width:10px;height:10px;border-radius:50%;flex-shrink:0;}
.vf-score-label{font-family:'Plus Jakarta Sans',sans-serif;font-size:1.25rem;font-weight:900;text-align:center;margin:.35rem 0 1rem;}

/* ── Result cards ──────────────────────────────────────────── */
.vf-rcard{
  border-radius:16px;padding:1rem 1.2rem;margin-bottom:.7rem;border-left:4px solid;
  box-shadow:var(--sh-sm),var(--hi);
  transition:transform .2s cubic-bezier(.34,1.56,.64,1),box-shadow .2s;
  animation:fadeUp .35s ease both;position:relative;overflow:hidden;
}
.vf-rcard:hover{transform:translateX(4px) rotate(.1deg);box-shadow:var(--sh);}
.vf-rcard-pass  {background:var(--pass-bg);border-color:var(--pass);}
.vf-rcard-fail  {background:var(--fail-bg);border-color:var(--fail);}
.vf-rcard-manual{background:var(--man-bg); border-color:var(--manual);}
.vf-badge{display:inline-flex;align-items:center;gap:.28rem;font-size:.63rem;font-weight:800;text-transform:uppercase;letter-spacing:.08em;border-radius:50px;padding:.18rem .65rem;margin-bottom:.4rem;}
.vf-badge-pass  {background:var(--pass);  color:#fff;box-shadow:0 2px 7px rgba(16,185,129,.4);}
.vf-badge-fail  {background:var(--fail);  color:#fff;box-shadow:0 2px 7px rgba(244,63,94,.4);}
.vf-badge-manual{background:var(--manual);color:#fff;box-shadow:0 2px 7px rgba(245,158,11,.4);}
.vf-rcard-rule{font-weight:700;font-size:.94rem;color:var(--text-h);margin-bottom:.38rem;}
.vf-rcard-ev  {font-size:.82rem;color:var(--text2);}
.vf-rcard-pg  {font-size:.74rem;color:var(--text3);margin-top:.1rem;}
.vf-rcard-fix {font-size:.81rem;color:#FCD34D;background:rgba(245,158,11,.15);border:1px solid rgba(245,158,11,.2);border-radius:8px;padding:.3rem .65rem;margin-top:.42rem;}

/* ── Fix list ──────────────────────────────────────────────── */
.vf-fix-row{display:flex;align-items:flex-start;gap:.7rem;padding:.7rem 0;border-bottom:1px solid var(--border);animation:fadeUp .3s ease both;}
.vf-fix-num{flex-shrink:0;width:23px;height:23px;background:rgba(244,63,94,.2);color:var(--coral);border-radius:50%;font-size:.7rem;font-weight:800;display:flex;align-items:center;justify-content:center;border:1px solid rgba(244,63,94,.3);}
.vf-fix-text{font-size:.87rem;color:var(--text);line-height:1.55;}
.vf-fix-rule{font-size:.71rem;color:var(--text3);margin-top:.12rem;}

/* ── Plan items ────────────────────────────────────────────── */
.vf-plan-item{background:var(--card2);border:1px solid var(--border);border-radius:11px;padding:.7rem .95rem;margin-bottom:.45rem;display:flex;align-items:flex-start;gap:.7rem;}
.vf-pm{flex-shrink:0;font-size:.63rem;font-weight:800;letter-spacing:.07em;text-transform:uppercase;border-radius:50px;padding:.18rem .6rem;}
.vf-pm-exact {background:rgba(99,102,241,.2); color:#818CF8;border:1px solid rgba(99,102,241,.3);}
.vf-pm-text  {background:rgba(34,211,238,.15);color:#22D3EE;border:1px solid rgba(34,211,238,.25);}
.vf-pm-manual{background:rgba(245,158,11,.15);color:#F59E0B;border:1px solid rgba(245,158,11,.25);}
.vf-plan-rule-text{font-size:.85rem;color:var(--text);line-height:1.45;}

/* ── Celebration ───────────────────────────────────────────── */
.vf-party{text-align:center;padding:.7rem 0;font-size:2.6rem;animation:burst 1.4s ease forwards;}

/* ── Footer ────────────────────────────────────────────────── */
.vf-footer{text-align:center;padding:1.8rem 0 .8rem;border-top:1px solid var(--border);margin-top:2.5rem;}
.vf-footer-logo{font-family:'Plus Jakarta Sans',sans-serif;font-size:1.05rem;font-weight:900;background:linear-gradient(135deg,#818CF8,#22D3EE);-webkit-background-clip:text;-webkit-text-fill-color:transparent;background-clip:text;margin-bottom:.35rem;}
.vf-footer-text{font-size:.77rem;color:var(--text3);}
.vf-footer-links{display:flex;justify-content:center;gap:1.4rem;margin-top:.7rem;flex-wrap:wrap;}
.vf-footer-link{font-size:.77rem;color:var(--text3);}

/* ── Expander ──────────────────────────────────────────────── */
.streamlit-expanderHeader{background:var(--card) !important;border-radius:11px !important;color:var(--text) !important;font-weight:600 !important;}

/* ── Responsive ────────────────────────────────────────────── */
@media(max-width:768px){
  .vf-hero-inner{padding:2rem 1.5rem;gap:1.4rem;}
  .vf-hero-right{width:170px;margin:0 auto;}
  .vf-h1{font-size:1.85rem;}
  .vf-dash{grid-template-columns:repeat(2,1fr);}
  .block-container{padding:0 1rem 2rem !important;}
  .vf-pills{flex-wrap:wrap;}
}
@media(max-width:480px){
  .vf-h1{font-size:1.6rem;}
  .vf-steps{grid-template-columns:repeat(2,1fr);}
}
</style>
"""

# ── Light mode overrides ──────────────────────────────────────
LIGHT_CSS = """
<style>
:root {
  --bg:       #F5F7FF !important;
  --bg2:      #EBF0FF !important;
  --card:     #FFFFFF !important;
  --card2:    #F3F6FF !important;
  --border:   #C8D5F0 !important;
  --text-h:   #101B3D !important;
  --text:     #334155 !important;
  --text2:    #4A5E80 !important;
  --text3:    #6B7DA0 !important;
  --indigo:   #4338CA !important;
  --indigo2:  #4F46E5 !important;
  --cyan:     #0891B2 !important;
  --mint:     #059669 !important;
  --coral:    #DC2626 !important;
  --amber:    #D97706 !important;
  --pass:     #059669 !important;
  --fail:     #DC2626 !important;
  --manual:   #D97706 !important;
  --pass-bg:  #ECFDF5 !important;
  --fail-bg:  #FEF2F2 !important;
  --man-bg:   #FFFBEB !important;
  --sh:       0 4px 20px rgba(16,27,61,.10),0 1px 5px rgba(16,27,61,.06) !important;
  --sh-sm:    0 2px 10px rgba(16,27,61,.07),0 1px 3px rgba(16,27,61,.04) !important;
  --hi:       inset 0 1px 0 rgba(255,255,255,1) !important;
  --inp-bg:   #F3F6FF !important;
  --inp-ph:   #9BA8CC !important;
  --btn-sec:  #E8EDFF !important;
  --btn-sec-t:#2E3F72 !important;
}
.stApp { background:#F5F7FF !important; }

/* Logo + badge on light */
.vf-logo-text{background:linear-gradient(135deg,#4338CA,#0891B2) !important;-webkit-background-clip:text !important;-webkit-text-fill-color:transparent !important;background-clip:text !important;}
.vf-nav-badge{color:#0891B2 !important;background:rgba(8,145,178,.1) !important;border-color:rgba(8,145,178,.3) !important;}

/* Orbs in light: multiply mode + reduced opacity */
.vf-orb{opacity:.14 !important;mix-blend-mode:multiply !important;filter:blur(100px) !important;}
.vf-orb-1{background:radial-gradient(circle,rgba(79,70,229,.35) 0%,transparent 70%) !important;}
.vf-orb-2{background:radial-gradient(circle,rgba(8,145,178,.3) 0%,transparent 70%) !important;}
.vf-orb-3{background:radial-gradient(circle,rgba(5,150,105,.25) 0%,transparent 70%) !important;}
.vf-grid{background-image:linear-gradient(rgba(67,56,202,.04) 1px,transparent 1px),linear-gradient(90deg,rgba(67,56,202,.04) 1px,transparent 1px) !important;}

/* Text */
.vf-sh{color:#101B3D !important;}
.vf-ss{color:#4A5E80 !important;}
.vf-step-name{color:#101B3D !important;font-weight:800 !important;}
.vf-step-desc{color:#334155 !important;}
.vf-sn{background:rgba(67,56,202,.1) !important;color:#4338CA !important;border-color:rgba(67,56,202,.2) !important;}
.vf-step:hover .vf-sn{background:#4338CA !important;color:#fff !important;}
.vf-tl-name{color:#101B3D !important;}
.vf-tl-desc{color:#334155 !important;}
.vf-metric-lbl{color:#6B7DA0 !important;}
.vf-ring-row{color:#101B3D !important;}
.vf-rcard-rule{color:#101B3D !important;}
.vf-rcard-ev{color:#334155 !important;}
.vf-rcard-pg{color:#6B7DA0 !important;}
.vf-rcard-fix{color:#92400E !important;background:rgba(217,119,6,.1) !important;border-color:rgba(217,119,6,.22) !important;}
.vf-fix-text{color:#101B3D !important;}
.vf-fix-rule{color:#6B7DA0 !important;}
.vf-fix-num{background:rgba(220,38,38,.1) !important;color:#DC2626 !important;border-color:rgba(220,38,38,.2) !important;}
.vf-plan-rule-text{color:#101B3D !important;}
.vf-pm-exact {background:rgba(67,56,202,.1)  !important;color:#3730A3 !important;border-color:rgba(67,56,202,.2) !important;}
.vf-pm-text  {background:rgba(8,145,178,.1)   !important;color:#0E7490 !important;border-color:rgba(8,145,178,.2) !important;}
.vf-pm-manual{background:rgba(217,119,6,.1)   !important;color:#B45309 !important;border-color:rgba(217,119,6,.2) !important;}

/* Input cards on light */
.st-key-rules_card > div,
.st-key-pdf_card   > div {
  background:#FFFFFF !important;
  border-color:#C8D5F0 !important;
  box-shadow:0 2px 12px rgba(16,27,61,.08),inset 0 1px 0 #fff !important;
}
.st-key-rules_card > div:focus-within,
.st-key-pdf_card   > div:focus-within {
  border-color:rgba(67,56,202,.5) !important;
  box-shadow:0 2px 12px rgba(16,27,61,.08),0 0 0 3px rgba(67,56,202,.1) !important;
}
.ic-title{color:#101B3D !important;}
.ic-hint {color:#6B7DA0 !important;}
.ic-wc   {color:#4A5E80 !important;}
.ic-wc-val{color:#4338CA !important;}
.ic-num  {background:#4338CA !important;}

/* Textarea on light */
.stTextArea textarea{background:#F3F6FF !important;color:#101B3D !important;border-color:#C8D5F0 !important;}
.stTextArea textarea::placeholder{color:#9BA8CC !important;}
.stTextArea textarea:focus{border-color:#4338CA !important;box-shadow:0 0 0 3px rgba(67,56,202,.1) !important;}
.stFileUploader > div{background:#F3F6FF !important;border-color:#C8D5F0 !important;}
.stFileUploader button{color:#101B3D !important;}

/* Expander on light */
.streamlit-expanderHeader{background:#FFFFFF !important;color:#101B3D !important;border-color:#C8D5F0 !important;}

/* Footer on light */
.vf-footer-logo{background:linear-gradient(135deg,#4338CA,#0891B2) !important;-webkit-background-clip:text !important;-webkit-text-fill-color:transparent !important;background-clip:text !important;}
.vf-footer-text{color:#6B7DA0 !important;}
.vf-footer-link{color:#6B7DA0 !important;}
</style>
"""

# ── Hero illustration ──────────────────────────────────────────
_DOC_SVG = """\
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 220 260" fill="none">
  <defs>
    <linearGradient id="dg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#2A3D7A"/>
      <stop offset="100%" stop-color="#070D22"/>
    </linearGradient>
    <linearGradient id="dg2" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#3D52A0"/>
      <stop offset="100%" stop-color="#0D1835"/>
    </linearGradient>
    <filter id="ds"><feDropShadow dx="6" dy="10" stdDeviation="12" flood-color="#00000060"/></filter>
    <filter id="glow"><feGaussianBlur stdDeviation="3" result="b"/><feComposite in="SourceGraphic" in2="b" operator="over"/></filter>
  </defs>
  <g transform="rotate(5 110 130)" opacity=".5">
    <rect x="30" y="20" width="140" height="185" rx="12" fill="url(#dg2)"/>
  </g>
  <g transform="rotate(-7 110 130)" filter="url(#ds)">
    <rect x="22" y="14" width="145" height="190" rx="13" fill="url(#dg)"/>
    <path d="M145 14 L167 36 L145 36 Z" fill="#040A18"/>
    <rect x="38" y="52" width="70" height="8" rx="4" fill="rgba(99,102,241,.55)"/>
    <rect x="38" y="72"  width="100" height="5" rx="2.5" fill="rgba(255,255,255,.18)"/>
    <rect x="38" y="83"  width="82"  height="5" rx="2.5" fill="rgba(255,255,255,.12)"/>
    <rect x="38" y="94"  width="93"  height="5" rx="2.5" fill="rgba(255,255,255,.12)"/>
    <rect x="38" y="112" width="98"  height="5" rx="2.5" fill="rgba(255,255,255,.18)"/>
    <rect x="38" y="123" width="66"  height="5" rx="2.5" fill="rgba(255,255,255,.12)"/>
    <rect x="38" y="134" width="88"  height="5" rx="2.5" fill="rgba(255,255,255,.12)"/>
    <rect x="38" y="152" width="84"  height="5" rx="2.5" fill="rgba(255,255,255,.18)"/>
    <rect x="38" y="163" width="58"  height="5" rx="2.5" fill="rgba(255,255,255,.12)"/>
    <rect x="38" y="174" width="78"  height="5" rx="2.5" fill="rgba(255,255,255,.12)"/>
  </g>
  <circle cx="152" cy="158" r="36" fill="rgba(34,211,238,.10)" stroke="#22D3EE" stroke-width="3" filter="url(#glow)"/>
  <circle cx="152" cy="158" r="24" fill="rgba(34,211,238,.06)" stroke="#22D3EE" stroke-width="1.5" stroke-dasharray="5 3"/>
  <line x1="170" y1="176" x2="188" y2="194" stroke="#22D3EE" stroke-width="5.5" stroke-linecap="round"/>
  <rect x="128" y="150" width="48" height="5" rx="2.5" fill="rgba(34,211,238,.4)"/>
  <circle cx="58"  cy="34"  r="2.5" fill="#818CF8" opacity=".7"/>
  <circle cx="176" cy="48"  r="2"   fill="#22D3EE" opacity=".6"/>
  <circle cx="42"  cy="210" r="2"   fill="#10B981" opacity=".5"/>
</svg>"""
_DOC_B64 = _b64.b64encode(_DOC_SVG.encode()).decode()
HERO_IMG  = f'<img src="data:image/svg+xml;base64,{_DOC_B64}" width="240" height="274" alt="Document illustration" style="display:block;">'

LOGO_SVG = """<svg width="36" height="36" viewBox="0 0 36 36" fill="none">
  <defs><linearGradient id="lg" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0%" stop-color="#6366F1"/><stop offset="100%" stop-color="#22D3EE"/>
  </linearGradient></defs>
  <rect width="36" height="36" rx="10" fill="#0C1330"/>
  <rect width="36" height="36" rx="10" fill="url(#lg)" opacity=".15"/>
  <path d="M9 10 L18 26 L27 10" stroke="url(#lg)" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round"/>
  <path d="M13 10 L18 20 L23 10" stroke="#22D3EE" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" opacity=".6"/>
</svg>"""

_W1 = "M0,60 C160,15 320,105 480,60 C640,15 800,105 960,60 C1120,15 1280,105 1440,60 C1600,15 1760,105 1920,60 C2080,15 2240,105 2400,60 C2560,15 2720,105 2880,60"
_W2 = "M0,75 C200,25 400,120 600,75 C800,25 1000,120 1200,75 C1400,25 1600,120 1800,75 C2000,25 2200,120 2400,75 C2600,25 2800,120 2880,75"
_W3 = "M0,45 C100,5 200,88 300,45 C400,5 500,88 600,45 C700,5 800,88 900,45 C1000,5 1100,88 1200,45 C1300,5 1400,88 1500,45 C1600,5 1700,88 1800,45 C1900,5 2000,88 2100,45 C2200,5 2300,88 2400,45 C2500,5 2600,88 2700,45 C2800,5 2880,88 2880,45"
WAVES_HTML = f"""<div style="position:fixed;inset:0;z-index:0;pointer-events:none;overflow:hidden;opacity:.055;">
  <svg style="position:absolute;bottom:0;width:200%;animation:wv1 20s linear infinite;" viewBox="0 0 2880 100" preserveAspectRatio="none">
    <path d="{_W1}" fill="none" stroke="#1E3A8A" stroke-width="2"/></svg>
  <svg style="position:absolute;bottom:0;width:200%;animation:wv2 28s linear infinite reverse;" viewBox="0 0 2880 100" preserveAspectRatio="none">
    <path d="{_W2}" fill="none" stroke="#2563EB" stroke-width="1.5" transform="translate(0 8)"/></svg>
  <svg style="position:absolute;bottom:0;width:200%;animation:wv3 35s linear infinite;" viewBox="0 0 2880 100" preserveAspectRatio="none">
    <path d="{_W3}" fill="none" stroke="#3B82F6" stroke-width="1" transform="translate(0 16)"/></svg>
</div>
<style>
@keyframes wv1{{0%{{transform:translateX(0)}}100%{{transform:translateX(-50%)}}}}
@keyframes wv2{{0%{{transform:translateX(0)}}100%{{transform:translateX(-50%)}}}}
@keyframes wv3{{0%{{transform:translateX(-50%)}}100%{{transform:translateX(0)}}}}
</style>"""


# ══════════════════════════════════════════════════════════════
#  AGENT LOGIC  — untouched
# ══════════════════════════════════════════════════════════════

def get_gemini_client():
    try:
        api_key = st.secrets["GEMINI_API_KEY"]
    except (KeyError, FileNotFoundError):
        st.error("API key not found. Add GEMINI_API_KEY to .streamlit/secrets.toml", icon="🔑")
        st.stop()
    if api_key == "YOUR_GEMINI_API_KEY_HERE" or not api_key.strip():
        st.error("API key is a placeholder — replace it with your real key.", icon="🔑")
        st.stop()
    return genai.Client(api_key=api_key)


def extract_pdf_data(pdf_bytes: bytes) -> dict:
    try:
        doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    except Exception as e:
        return {"error": f"Could not open PDF: {e}"}
    page_count, pages_text, pages_wc, all_headings = len(doc), [], [], []
    for page_num, page in enumerate(doc, start=1):
        text  = page.get_text("text")
        words = text.split()
        pages_text.append(text)
        pages_wc.append(len(words))
        for line in text.splitlines():
            line = line.strip()
            if not line: continue
            if len(line.split()) <= 7 and not line.endswith(".") and (
                line.istitle() or line.isupper()
            ):
                all_headings.append({"heading": line, "page": page_num})
    total_words  = sum(pages_wc)
    full_text    = "\n--- PAGE BREAK ---\n".join(pages_text)
    char_no_sp   = sum(1 for c in full_text if not c.isspace())
    char_with_sp = len(full_text)
    if total_words < 10 and page_count > 0:
        return {"error": "This PDF appears to be scanned (no selectable text). Export from Word/Google Docs as PDF."}
    return {
        "page_count": page_count, "word_count": total_words,
        "char_count_no_spaces": char_no_sp, "char_count_with_spaces": char_with_sp,
        "headings": all_headings, "full_text": full_text,
    }


def run_exact_checks(pdf_data: dict) -> dict:
    return {k: pdf_data[k] for k in (
        "page_count","word_count","char_count_no_spaces","char_count_with_spaces","headings"
    )}


def build_prompt(rules: str, pdf_data: dict, exact: dict) -> str:
    truncated = pdf_data["full_text"][:8000]
    if len(pdf_data["full_text"]) > 8000:
        truncated += "\n\n[... document truncated ...]"
    return f"""
You are VeriFlow, an AI agent that checks student reports.
Follow these FIVE steps and return a single JSON object.

EXACT MEASUREMENTS — DO NOT OVERRIDE:
  Pages           : {exact['page_count']}
  Words           : {exact['word_count']}
  Chars (no sp.)  : {exact['char_count_no_spaces']}
  Chars (w/ sp.)  : {exact['char_count_with_spaces']}
  Headings (Python): {json.dumps(exact['headings'], indent=2)}

TEACHER'S RULES:
{rules}

REPORT TEXT (first 8000 chars):
{truncated}

STEP 1 — PLAN: assign verify_method: "exact"|"text"|"manual"
STEP 2 — USE TOOLS: use exact measurements for all numeric rules
STEP 3 — JUDGE: verdict "Pass"|"Fail"|"Check manually", evidence (<=25 words), page (0=doc-wide), fix_note
STEP 4 — VERIFY: re-examine every Fail, remove false alarms
STEP 5 — ACT: prioritised fix list, Fail first then Manual

Return ONLY valid JSON, no markdown:
{{"plan":[{{"rule_number":1,"rule_text":"...","verify_method":"exact|text|manual"}}],
"results":[{{"rule_number":1,"rule_text":"...","verdict":"Pass|Fail|Check manually","evidence":"...","page":0,"fix_note":"..."}}],
"fix_list":[{{"priority":1,"rule_number":1,"action":"..."}}],
"summary":"One or two plain-English sentences."}}""".strip()


def call_gemini(client, prompt: str) -> dict:
    try:
        response = client.models.generate_content(model=GEMINI_MODEL, contents=prompt)
        raw = response.text.strip()
        if raw.startswith("```"):
            raw = re.sub(r"^```[a-z]*\n?", "", raw)
            raw = re.sub(r"\n?```$", "", raw)
        return json.loads(raw)
    except json.JSONDecodeError as e:
        st.error(f"Gemini returned invalid JSON ({e}). Try again.", icon="🤖"); st.stop()
    except Exception as e:
        err = str(e).lower()
        if "quota" in err or "429" in err or "rate" in err:
            st.error("Gemini rate limit — wait a minute and try again.", icon="⏳")
        elif "api_key" in err or "403" in err or "invalid" in err:
            st.error("Invalid API key.", icon="🔑")
        else:
            st.error(f"Gemini API error: {e}", icon="❌")
        st.stop()


def _safe_latin1(text: str) -> str:
    for src, dst in {
        "\u2018":"'","\u2019":"'","\u201c":'"',"\u201d":'"',
        "\u2013":"-","\u2014":"-","\u2026":"..."
    }.items():
        text = text.replace(src, dst)
    return text.encode("latin-1", errors="replace").decode("latin-1")


def build_checklist_pdf(results, fix_list, summary):
    pdf = FPDF(); pdf.add_page(); pdf.set_margins(15,15,15)
    pdf.set_font("Helvetica","B",16)
    pdf.cell(0,10,_safe_latin1("VeriFlow - Submission Checklist"),ln=True,align="C")
    pdf.set_font("Helvetica","",10)
    pdf.multi_cell(0,7,_safe_latin1(summary),align="C"); pdf.ln(4)
    sym={"Pass":"[PASS]","Fail":"[FAIL]","Check manually":"[CHECK]"}
    pdf.set_font("Helvetica","B",11); pdf.cell(0,8,"Rule-by-Rule Results",ln=True)
    for r in results:
        pdf.set_font("Helvetica","B",9)
        pdf.multi_cell(0,6,_safe_latin1(
            f"{sym.get(r.get('verdict',''),'[?]')}  "
            f"Rule {r.get('rule_number','?')}: {r.get('rule_text','')}"
        ))
        if r.get("evidence"):
            pdf.set_font("Helvetica","",8)
            pdf.multi_cell(0,5,_safe_latin1(f"   Evidence: {r['evidence']}"))
        if r.get("fix_note"):
            pdf.set_font("Helvetica","I",8)
            pdf.multi_cell(0,5,_safe_latin1(f"   Fix: {r['fix_note']}"))
        pdf.ln(1)
    if fix_list:
        pdf.ln(3); pdf.set_font("Helvetica","B",11)
        pdf.cell(0,8,"Prioritised Fix List",ln=True)
        pdf.set_font("Helvetica","",9)
        for item in fix_list:
            pdf.multi_cell(0,6,_safe_latin1(
                f"{item.get('priority','?')}. Rule {item.get('rule_number','?')}: "
                f"{item.get('action','')}"
            ))
            pdf.ln(1)
    return bytes(pdf.output())


def _make_sample_pdf(text):
    pdf = FPDF(); pdf.add_page(); pdf.set_margins(15,15,15)
    pdf.set_font("Helvetica","",11); pdf.set_auto_page_break(auto=True,margin=15)
    for line in text.splitlines():
        line = line.strip()
        if not line: pdf.ln(4)
        elif len(line.split()) <= 4 and line.istitle():
            pdf.set_font("Helvetica","B",13); pdf.cell(0,9,line,ln=True)
            pdf.set_font("Helvetica","",11)
        else: pdf.multi_cell(0,6,line)
    return bytes(pdf.output())


def _esc(t):
    return t.replace("&","&amp;").replace("<","&lt;").replace(">","&gt;")


# ══════════════════════════════════════════════════════════════
#  SCORE RING
# ══════════════════════════════════════════════════════════════
def _score_ring(passed, failed, manual, total):
    if total == 0: return ""
    R = 54; cx = cy = 68; C = 2 * 3.14159 * R
    pct = int(passed/total*100)
    col = "#10B981" if pct==100 else ("#F59E0B" if pct>=70 else "#F43F5E")
    lbl = "Ready to Submit! 🎉" if pct==100 else ("Almost There ✨" if pct>=70 else "Needs Work 🔧")

    def seg(val, offset, color):
        d = val/total*C
        return (f'<circle cx="{cx}" cy="{cy}" r="{R}" fill="none" stroke="{color}" '
                f'stroke-width="16" stroke-dasharray="{d:.1f} {C:.1f}" '
                f'stroke-dashoffset="{offset:.1f}" transform="rotate(-90 {cx} {cy})" '
                f'stroke-linecap="round"/>')

    party = '<div class="vf-party">🎉</div>' if pct == 100 else ""
    ring = f"""
    <svg width="136" height="136" viewBox="0 0 136 136">
      <circle cx="{cx}" cy="{cy}" r="{R}" fill="none" stroke="rgba(99,102,241,.15)" stroke-width="16"/>
      {seg(passed, 0,                   '#10B981') if passed else ''}
      {seg(failed, -(passed/total*C),   '#F43F5E') if failed else ''}
      {seg(manual, -((passed+failed)/total*C), '#F59E0B') if manual else ''}
      <text x="{cx}" y="{cy-8}" text-anchor="middle"
            font-family="'Plus Jakarta Sans',sans-serif" font-size="22" font-weight="900"
            fill="{col}">{pct}%</text>
      <text x="{cx}" y="{cy+11}" text-anchor="middle"
            font-family="Inter,sans-serif" font-size="9" font-weight="600"
            fill="var(--text3)">SCORE</text>
    </svg>"""
    legend = f"""
    <div class="vf-ring-legend">
      <div class="vf-ring-row"><div class="vf-ring-dot" style="background:#10B981"></div>Passed &nbsp;<strong>{passed}</strong></div>
      <div class="vf-ring-row"><div class="vf-ring-dot" style="background:#F43F5E"></div>Failed &nbsp;<strong>{failed}</strong></div>
      <div class="vf-ring-row"><div class="vf-ring-dot" style="background:#F59E0B"></div>Check manually &nbsp;<strong>{manual}</strong></div>
    </div>"""
    return f"""{party}<div class="vf-ring-wrap">{ring}{legend}</div>
<div class="vf-score-label" style="color:{col};">{lbl}</div>"""


# ══════════════════════════════════════════════════════════════
#  RESULT CARD
# ══════════════════════════════════════════════════════════════
def _rcard(r):
    v    = r.get("verdict","Check manually")
    rcls = {"Pass":"vf-rcard-pass","Fail":"vf-rcard-fail"}.get(v,"vf-rcard-manual")
    bcls = {"Pass":"vf-badge-pass","Fail":"vf-badge-fail"}.get(v,"vf-badge-manual")
    icon = {"Pass":"✓","Fail":"✗"}.get(v,"⚠")
    ev   = _esc(r.get("evidence",""))
    fix  = _esc(r.get("fix_note",""))
    rule = _esc(r.get("rule_text",""))
    pg   = r.get("page",0)
    ptxt = f"Page {pg}" if pg and pg>0 else "Document-wide"
    rnum = r.get("rule_number","?")
    ev_h = (f'<div class="vf-rcard-ev">📌 {ev}</div>'
            f'<div class="vf-rcard-pg">📄 {ptxt}</div>') if ev else ""
    fix_h = f'<div class="vf-rcard-fix">🔧 {fix}</div>' if fix else ""
    return f"""
<div class="vf-rcard {rcls}">
  <span class="vf-badge {bcls}">{icon} {v}</span>
  <div class="vf-rcard-rule">Rule {rnum} — {rule}</div>
  {ev_h}{fix_h}
</div>"""


# ══════════════════════════════════════════════════════════════
#  RENDER RESULTS
# ══════════════════════════════════════════════════════════════
def _render_results(result):
    if not result: return
    plan     = result.get("plan",     [])
    results  = result.get("results",  [])
    fix_list = result.get("fix_list", [])
    summary  = result.get("summary",  "")
    total    = len(results)
    passed   = sum(1 for r in results if r.get("verdict")=="Pass")
    failed   = sum(1 for r in results if r.get("verdict")=="Fail")
    manual   = sum(1 for r in results if r.get("verdict")=="Check manually")
    pct      = int(passed/total*100) if total else 0
    col_s    = "#10B981" if pct==100 else ("#F59E0B" if pct>=70 else "#F43F5E")

    st.html("<div style='height:1.2rem'></div>")
    st.html('<div class="vf-sh">📊 Results</div>')
    if summary:
        st.html(f'<div class="vf-ss">{_esc(summary)}</div>')

    # Metric tiles
    tiles = "".join(
        f'<div class="vf-metric" style="--ac:{c}">'
        f'<div class="vf-metric-num" style="color:{c}">{v}</div>'
        f'<div class="vf-metric-lbl">{l}</div></div>'
        for c,v,l in [
            (col_s, f"{pct}%", "Score"),
            ("#10B981", str(passed), "Passed"),
            ("#F43F5E", str(failed), "Failed"),
            ("#F59E0B", str(manual), "Manual"),
        ]
    )
    st.html(f'<div class="vf-dash">{tiles}</div>')
    st.html(_score_ring(passed, failed, manual, total))
    st.divider()

    # Verification plan
    with st.expander("🗺️ Verification plan — how each rule was checked", expanded=False):
        mmap  = {"exact":"vf-pm-exact","text":"vf-pm-text","manual":"vf-pm-manual"}
        imap  = {"exact":"🔢","text":"📖","manual":"👁️"}
        for item in plan:
            m  = item.get("verify_method","")
            mc = mmap.get(m,"vf-pm-manual")
            mi = imap.get(m,"❓")
            st.html(f"""
            <div class="vf-plan-item">
              <span class="vf-pm {mc}">{mi} {m.upper()}</span>
              <span class="vf-plan-rule-text">
                <strong>Rule {item.get('rule_number','?')}:</strong>
                {_esc(item.get('rule_text',''))}
              </span>
            </div>""")

    # Result cards with filter
    st.html('<div class="vf-sh" style="margin-top:.6rem;">📋 Rule-by-rule results</div>')
    if "result_filter" not in st.session_state:
        st.session_state["result_filter"] = "All"
    tab = st.segmented_control(
        "Filter", options=["All","Failed","Manual","Passed"],
        key="result_filter", label_visibility="collapsed",
    )
    active = tab or "All"
    order  = {"Fail":0,"Check manually":1,"Pass":2}
    for r in sorted(results, key=lambda r: order.get(r.get("verdict","Pass"),3)):
        v = r.get("verdict","")
        if active=="Failed"  and v!="Fail":           continue
        if active=="Manual"  and v!="Check manually": continue
        if active=="Passed"  and v!="Pass":           continue
        st.html(_rcard(r))
    st.divider()

    # Fix list
    if fix_list:
        st.html('<div class="vf-sh">🔧 Prioritised fix list</div>')
        st.html('<div class="vf-ss">Address these in order to maximise your score.</div>')
        rows = "".join(f"""
        <div class="vf-fix-row">
          <div class="vf-fix-num">{item.get('priority','?')}</div>
          <div>
            <div class="vf-fix-text">{_esc(item.get('action',''))}</div>
            <div class="vf-fix-rule">Rule {item.get('rule_number','?')}</div>
          </div>
        </div>""" for item in fix_list)
        st.html(f"<div>{rows}</div>")
    else:
        st.success("All rules passed — your report is ready to submit! 🎉")
    st.divider()

    # Download
    st.html('<div class="vf-sh">⬇️ Download checklist</div>')
    try:
        pdf_bytes = build_checklist_pdf(results, fix_list, summary)
        st.download_button(
            label="Download checklist (PDF)",
            data=pdf_bytes,
            file_name="veriflow_checklist.pdf",
            mime="application/pdf",
            key="dl_btn",
            width="stretch",
        )
    except Exception as e:
        st.warning(f"Could not generate PDF: {e}")


# ══════════════════════════════════════════════════════════════
#  FAQ
# ══════════════════════════════════════════════════════════════
def _render_faq():
    st.html("<div style='height:.8rem'></div>")
    st.html('<div class="vf-sh">❓ Frequently asked questions</div>')
    faqs = [
        ("What can VeriFlow check?",
         "Any rule that can be verified from text: page count, word count, character count, section headings, and content presence. Rules about diagrams, handwriting, or visual formatting are marked \"Check manually\"."),
        ("Why do I need a text-based PDF?",
         "Scanned PDFs are images — VeriFlow can't read image pixels. Export from Word or Google Docs as PDF to get selectable text."),
        ("Will VeriFlow write my report for me?",
         "No. VeriFlow only reads and checks your report. It never generates, edits, or suggests report content."),
        ("How accurate are the counts?",
         "Page count, word count, and character count are measured directly by Python from your PDF — not estimated by AI. The AI handles language understanding only."),
        ("Is my report stored or shared?",
         "VeriFlow does not save your report, but its text is sent to Google's Gemini API for checking. Don't upload private or confidential information."),
        ("Can I use my own submission rules?",
         "Yes — paste any rules as numbered or plain text. VeriFlow reads them and builds a verification plan automatically."),
    ]
    for q, a in faqs:
        with st.expander(f"💬 {q}"):
            st.markdown(a)


# ══════════════════════════════════════════════════════════════
#  FOOTER
# ══════════════════════════════════════════════════════════════
def _render_footer():
    st.html("""
    <div class="vf-footer">
      <div class="vf-footer-logo">✦ VeriFlow</div>
      <div class="vf-footer-text">Verify before you submit. Built for a hackathon with ♥</div>
      <div class="vf-footer-links">
        <span class="vf-footer-link">Powered by Google Gemini</span>
        <span class="vf-footer-link">·</span>
        <span class="vf-footer-link">Built with Streamlit</span>
        <span class="vf-footer-link">·</span>
        <span class="vf-footer-link">PyMuPDF for PDF parsing</span>
      </div>
    </div>""")


# ══════════════════════════════════════════════════════════════
#  MAIN
# ══════════════════════════════════════════════════════════════
def main():
    # CSS
    st.html(MASTER_CSS)

    # Theme
    if "dark_mode" not in st.session_state:
        st.session_state["dark_mode"] = True
    dark = st.session_state["dark_mode"]
    if not dark:
        st.html(LIGHT_CSS)

    # Background
    st.html("""<div class="vf-mesh" aria-hidden="true">
      <div class="vf-orb vf-orb-1"></div>
      <div class="vf-orb vf-orb-2"></div>
      <div class="vf-orb vf-orb-3"></div>
      <div class="vf-grid"></div>
    </div>""")
    st.html(WAVES_HTML)

    # Navbar
    nc, tc = st.columns([10, 2])
    with nc:
        st.html(f"""<div class="vf-nav">
          <div class="vf-logo-wrap">{LOGO_SVG}
            <span class="vf-logo-text">VeriFlow</span>
          </div>
          <span class="vf-nav-badge">AI-POWERED</span>
          <span class="vf-nav-spacer"></span>
        </div>""")
    with tc:
        st.html("<div style='height:.85rem'></div>")
        tlbl = "Light mode" if dark else "Dark mode"
        if st.button(tlbl, key="theme_btn"):
            st.session_state["dark_mode"] = not dark
            st.rerun()

    # Hero
    particles = "".join(
        f'<div class="vf-hero-pt" style="width:{s}px;height:{s}px;top:{t}%;left:{l}%;opacity:{o};--d:{d}s;animation-delay:{ad}s;"></div>'
        for s,t,l,o,d,ad in [(6,15,10,.7,7,0),(4,70,80,.5,9,1),(8,40,90,.6,8,2),(5,80,25,.4,11,.5),(7,25,60,.5,6,1.5)]
    )
    lines = "".join(
        f'<div class="vf-hero-ln" style="top:{t}%;left:{l}%;width:{w}px;animation:pulse {d}s ease-in-out infinite;animation-delay:{ad}s;"></div>'
        for t,l,w,d,ad in [(20,5,120,4,0),(60,70,80,5,1),(80,20,160,3.5,2)]
    )
    st.html(f"""
    <div class="vf-hero">
      <div class="vf-hero-bg">{particles}{lines}</div>
      <div class="vf-hero-inner">
        <div class="vf-hero-left">
          <div class="vf-eyebrow">AI Report Verification Agent</div>
          <h1 class="vf-h1">Know if your report is<br><span class="accent">ready to submit.</span></h1>
          <p class="vf-sub">Paste your teacher's rules, upload your PDF — VeriFlow's 5-step AI agent checks every rule and tells you exactly what to fix before the deadline.</p>
          <div class="vf-pills">
            <span class="vf-pill">✓ Exact page &amp; word counts</span>
            <span class="vf-pill">✓ Section heading check</span>
            <span class="vf-pill">✓ AI language check</span>
            <span class="vf-pill">✓ False-alarm removal</span>
          </div>
        </div>
        <div class="vf-hero-right">
          {HERO_IMG}
          <div class="vf-bfloat p">✓ Pass</div>
          <div class="vf-bfloat f">✗ Fix needed</div>
          <div class="vf-bfloat m">⚠ Review</div>
        </div>
      </div>
    </div>""")

    # How it works
    st.html("""
    <div class="vf-sh" style="margin-top:.2rem;">⚙️ How it works</div>
    <div class="vf-ss">Five deterministic steps — no guessing, no hallucination.</div>
    <div class="vf-steps">
      <div class="vf-step"><span class="vf-sn">1</span><span class="vf-si">🗺️</span>
        <div class="vf-step-name">Plan</div><div class="vf-step-desc">Assign a check method to each rule</div></div>
      <div class="vf-step"><span class="vf-sn">2</span><span class="vf-si">🔬</span>
        <div class="vf-step-name">Inspect</div><div class="vf-step-desc">Python counts pages, words, characters</div></div>
      <div class="vf-step"><span class="vf-sn">3</span><span class="vf-si">⚖️</span>
        <div class="vf-step-name">Judge</div><div class="vf-step-desc">AI marks every rule Pass, Fail or Manual</div></div>
      <div class="vf-step"><span class="vf-sn">4</span><span class="vf-si">🔁</span>
        <div class="vf-step-name">Verify</div><div class="vf-step-desc">Re-examines Fails to remove false alarms</div></div>
      <div class="vf-step"><span class="vf-sn">5</span><span class="vf-si">📋</span>
        <div class="vf-step-name">Act</div><div class="vf-step-desc">Builds fix list + downloadable checklist</div></div>
    </div>""")

    st.divider()

    # ── INPUT CARDS ───────────────────────────────────────────
    st.html('<div class="vf-sh">📝 Check your report</div>')
    st.html('<div class="vf-ss">Fill in both cards, then run the check.</div>')
    col_a, col_b = st.columns(2, gap="large")

    with col_a:
        with st.container(key="rules_card"):
            st.html('<div class="ic-head"><span class="ic-num">1</span>'
                    '<span class="ic-title">Paste your rules</span></div>'
                    '<div class="ic-hint">Your teacher\'s submission rules — numbered or plain text.</div>')
            rules_input = st.text_area(
                label="Submission rules",
                label_visibility="collapsed",
                height=240,
                placeholder=(
                    "1. At least 5 pages.\n"
                    "2. Word count 1500–3000.\n"
                    "3. Sections: Abstract, Introduction, Conclusion.\n"
                    "4. Diagrams need captions (Check manually)."
                ),
                key="rules_box",
            )
            wc = len(rules_input.split()) if rules_input.strip() else 0
            st.html(f'<div class="ic-wc"><span class="ic-wc-val">{wc}</span> word{"s" if wc!=1 else ""} in rules</div>')

    with col_b:
        with st.container(key="pdf_card"):
            st.html('<div class="ic-head"><span class="ic-num">2</span>'
                    '<span class="ic-title">Upload your report (PDF)</span></div>'
                    '<div class="ic-hint">Must be a text-based PDF — not a scanned image.</div>')
            uploaded_file = st.file_uploader(
                "Upload PDF",
                label_visibility="collapsed",
                type=["pdf"],
                key="pdf_upload",
            )
            if uploaded_file:
                # Show file metadata immediately after upload
                try:
                    raw_bytes = uploaded_file.read()
                    uploaded_file.seek(0)   # reset so extract_pdf_data can re-read
                    quick = extract_pdf_data(raw_bytes)
                    if "error" not in quick:
                        st.html(
                            f'<div class="ic-file-ok">📄 {_esc(uploaded_file.name)}</div>'
                            f'<div class="ic-file-meta">'
                            f'{uploaded_file.size/1024:.1f} KB &nbsp;·&nbsp; '
                            f'{quick["page_count"]} page{"s" if quick["page_count"]!=1 else ""} &nbsp;·&nbsp; '
                            f'{quick["word_count"]:,} words'
                            f'</div>'
                        )
                    else:
                        st.html(f'<div class="ic-file-ok">📄 {_esc(uploaded_file.name)}</div>')
                except Exception:
                    st.html(f'<div class="ic-file-ok">📄 {_esc(uploaded_file.name)}</div>')

    # Sample + notices
    if st.session_state.get("use_sample"):
        rules_input = st.session_state["sample_rules"]
        st.info(
            "Sample loaded. The report intentionally **fails Rule 1** (too short) "
            "and **Rule 3** (missing 'Results' heading). Click **Run check** to continue.",
            icon="✨",
        )

    st.html("<div style='height:.8rem'></div>")

    # ── BUTTONS ───────────────────────────────────────────────
    run = st.button(
        ":material/play_arrow: Run check",
        type="primary", key="run_btn", width="stretch",
    )
    if st.button("Try with sample data", key="sample_btn"):
        st.session_state["rules_box"]    = SAMPLE_RULES
        st.session_state["use_sample"]   = True
        st.session_state["sample_rules"] = SAMPLE_RULES

    # ── EMPTY STATE ───────────────────────────────────────────
    if not run and not st.session_state.get("last_result"):
        st.html("""<div style="text-align:center;padding:2.5rem 1rem;">
          <div style="font-size:3.5rem;animation:bounce 2s ease-in-out infinite;">📄</div>
          <p style="color:var(--text2);font-size:.98rem;margin-top:.7rem;">
            Fill in both cards above, then click <strong>Run check</strong>.
          </p></div>""")
        _render_faq()
        _render_footer()
        return

    if not run:
        _render_results(st.session_state["last_result"])
        _render_faq()
        _render_footer()
        return

    # ── VALIDATION ────────────────────────────────────────────
    use_sample = st.session_state.get("use_sample", False)
    if not rules_input.strip():
        st.warning("Paste your submission rules or click **Try with sample data**.")
        return
    pdf_bytes = None
    if uploaded_file:
        uploaded_file.seek(0)
        pdf_bytes = uploaded_file.read()
    elif use_sample:
        pdf_bytes = _make_sample_pdf(SAMPLE_REPORT_TEXT)
    else:
        st.warning("Upload a PDF report or click **Try with sample data**.")
        return

    client = get_gemini_client()

    # ── PROGRESS TIMELINE ─────────────────────────────────────
    st.divider()
    st.html('<div class="vf-sh">⚙️ Agent running…</div>')
    tl_slot = st.empty()
    STEPS = [
        ("🔍","Read PDF",    "Extracting text, page count, word count, headings"),
        ("🔢","Exact checks","Python counts pages, words, characters"),
        ("⚖️","Judge",       "AI marks every rule Pass / Fail / Manual"),
        ("🔁","Verify",      "Re-examining Fails to remove false alarms"),
        ("📋","Act",         "Building fix list and summary"),
    ]
    def _tl(active):
        rows = ""
        for i,(ico,name,desc) in enumerate(STEPS):
            bg = "#10B981" if i<active else ("#6366F1" if i==active else "#1E2D55")
            rows += (f'<div class="vf-tl-row" style="animation-delay:{i*.1}s">'
                     f'<div class="vf-tl-dot" style="background:{bg};">{ico}</div>'
                     f'<div><div class="vf-tl-name">{name}</div>'
                     f'<div class="vf-tl-desc">{desc}</div></div></div>')
        tl_slot.html(f'<div class="vf-tl">{rows}</div>')

    _tl(0)
    pdf_data = extract_pdf_data(pdf_bytes)
    if "error" in pdf_data:
        st.error(pdf_data["error"]); st.stop()

    _tl(1)
    exact = run_exact_checks(pdf_data)

    _tl(2)
    prompt = build_prompt(rules_input, pdf_data, exact)
    result = call_gemini(client, prompt)
    _tl(5)

    st.session_state["last_result"] = result
    st.session_state["use_sample"]  = False

    _render_results(result)
    _render_faq()
    _render_footer()


if __name__ == "__main__":
    main()
