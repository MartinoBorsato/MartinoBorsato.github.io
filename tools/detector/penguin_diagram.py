"""Draws the b -> s l+ l- loop diagram over the penguin (coordinates in the 880 x 620 picture)."""
import base64,math,sys,pathlib
from playwright.sync_api import sync_playwright
src,out,labels=sys.argv[1],sys.argv[2],len(sys.argv)>3 and sys.argv[3]=='labels'
C,R=(440,288),84; TH=math.radians(33); A=(C[0]-R*math.cos(TH),C[1]-R*math.sin(TH)); B=(C[0]+R*math.cos(TH),A[1]); D=(440,C[1]+R); V=(440,452); L1,L2=(362,514),(518,514); s=.318
Q0=(118,A[1]+(A[0]-118)*s); Q1=(762,Q0[1])
P=lambda pts:'M'+' L'.join(f'{x:.1f} {y:.1f}' for x,y in pts)
def wline(p,q,n,amp):
    dx,dy=q[0]-p[0],q[1]-p[1]; l=math.hypot(dx,dy); return P([(p[0]+dx*t-dy/l*amp*math.sin(2*math.pi*n*t),p[1]+dy*t+dx/l*amp*math.sin(2*math.pi*n*t)) for t in [i/160 for i in range(161)]])
def warc(n,amp):
    a0,a1=math.pi+TH,2*math.pi-TH; return P([(C[0]+(R+amp*math.sin(2*math.pi*n*t))*math.cos(a0+(a1-a0)*t),C[1]+(R+amp*math.sin(2*math.pi*n*t))*math.sin(a0+(a1-a0)*t)) for t in [i/240 for i in range(241)]])
arc=P([(C[0]+R*math.cos(a),C[1]+R*math.sin(a)) for a in [math.pi+TH-(math.pi+2*TH)*i/120 for i in range(121)]])
paths=[P([Q0,A]),P([B,Q1]),arc,warc(4,9),wline(D,V,2.5,9),P([V,L1]),P([V,L2])]
def head(p,ang,z=15): return f'<path d="M{z} 0 L{-z*.75} {-z*.8} L{-z*.75} {z*.8} Z" transform="translate({p[0]:.1f} {p[1]:.1f}) rotate({math.degrees(ang):.1f})"/>'
on=lambda p,q,t:(p[0]+(q[0]-p[0])*t,p[1]+(q[1]-p[1])*t); an=lambda p,q:math.atan2(q[1]-p[1],q[0]-p[0])
g=lambda a:(C[0]+R*math.cos(a),C[1]+R*math.sin(a))
heads=[head(on(Q0,A,.52),an(Q0,A)),head(on(B,Q1,.52),an(B,Q1)),head(g(math.radians(140)),math.radians(50)),head(g(math.radians(40)),math.radians(-50)),head(on(V,L2,.62),an(V,L2),13),head(on(V,L1,.5),an(L1,V),13)]
dots=''.join(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="9"/>' for x,y in (A,B,D,V))
T=[(90,Q0[1]+10,'b'),(790,Q1[1]+10,'s'),(440,272,'W'),(440,350,'t'),(476,428,'γ'),(328,554,'<tspan font-family="M">ℓ</tspan><tspan dy="-14" font-size="32">+</tspan>'),(556,554,'<tspan font-family="M">ℓ</tspan><tspan dy="-14" font-size="32">−</tspan>')] if labels else []
txt=''.join(f'<text x="{x}" y="{y}" text-anchor="middle">{t}</text>' for x,y,t in T)
F=pathlib.Path('/home/claude/site/static/fonts'); f,f2=(base64.b64encode((F/n).read_bytes()).decode() for n in ('STIXTwoText-SemiBoldItalic.otf','STIXTwoMath-Regular.otf'))
col,halo='#c4304f','#ffffff'
svg=f'''<svg xmlns="http://www.w3.org/2000/svg" width="880" height="620" style="position:absolute;inset:0"><g fill="none" stroke-linecap="round" stroke-linejoin="round"><g stroke="{halo}" stroke-width="13.5">{"".join(f'<path d="{d}"/>' for d in paths)}</g></g>
<g fill="{halo}" stroke="{halo}" stroke-width="5.5" stroke-linejoin="round">{"".join(heads)}{dots}</g><g fill="none" stroke="{col}" stroke-width="7.5" stroke-linecap="round" stroke-linejoin="round">{"".join(f'<path d="{d}"/>' for d in paths)}</g><g fill="{col}">{"".join(heads)}{dots}</g><g fill="{col}" stroke="{halo}" stroke-width="7" stroke-linejoin="round" paint-order="stroke" font-family="L" font-size="48">{txt}</g></svg>'''
im=base64.b64encode(open(src,'rb').read()).decode()
html=f'<style>@font-face{{font-family:L;src:url(data:font/otf;base64,{f})}}@font-face{{font-family:M;src:url(data:font/otf;base64,{f2})}}body{{margin:0;background:none}}</style><img src="data:image/png;base64,{im}" width="880" height="620" style="position:absolute;inset:0">{svg}'
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox']); q=b.new_page(viewport={'width':880,'height':620}); q.set_content(html); q.wait_for_timeout(400); q.screenshot(path=out,omit_background=True); b.close()
