"""the Flagship's floor plan with the doubled hangar and its parking spots"""
import sys;sys.path[:0]=['/home/user/ship/src'];import layout as L
from PIL import Image,ImageDraw,ImageFont
S=6.2;W,H=int(240*S),int(388*S);im=Image.new('RGB',(W,H),(14,17,22));D=ImageDraw.Draw(im)
fb=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',30);fs=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',21);ft=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',17)
P=lambda x,y:(W/2+x*S,(73-y)*S)       # bow at the top
DECK=[(-1088,56),(-1120,104),(-1150,114),(-1385,114),(-1428,106),(-1442,94)];o=[(w,y+1137) for y,w in DECK];D.polygon([P(x,y) for x,y in o]+[P(-x,y) for x,y in o[::-1]],fill=(36,41,49),outline=(90,98,110))
for n,(x0,x1,y0,y1,z,h) in L.ROOMS.items():
    c=(58,92,140) if n=='hangar' else (120,78,52) if n=='hellpod_bay' else (130,110,50) if n=='bridge' else (70,76,86) if n=='concourse' else (56,86,70)
    D.rectangle([P(x0,y1),P(x1,y0)],fill=c,outline=(200,205,215));t=n.replace('_',' ');b=D.textbbox((0,0),t,font=fs)
    if n!='hangar':D.text((P((x0+x1)/2,(y0+y1)/2)[0]-b[2]/2,P(0,(y0+y1)/2)[1]-12),t,font=fs,fill=(240,240,240))
D.rectangle([P(-45,-150),P(45,-270)],outline=(255,255,255),width=1);D.text(P(-44,-258),'old hangar',font=ft,fill=(200,210,225))
CRAFT={'pelican':('Pelican',19,24),'eagle_1':('Eagle 1',15.2,21),'buzzard':('Buzzard',22,19),'spare':('arrivals',0,0),'eagle_2':('Eagle 2',15.2,21),'buzzard_2':('Buzzard 2',22,19),'bay_7':('free bay',0,0),'bay_8':('free bay',0,0)}
for k,((x,y,z),hd,w,l,h) in L.PARKING.items():
    new=k in('eagle_2','buzzard_2','bay_7','bay_8');c=(255,200,40) if new else (230,230,230);a,b=P(x-16.3,y+16.3),P(x+16.3,y-16.3);D.ellipse([a,b],outline=c,width=3)
    nm,cw,cl=CRAFT[k]
    if cw:D.polygon([P(x,y-cl/2),P(x+cw/2,y+cl*.15),P(x+cw*.18,y+cl/2),P(x-cw*.18,y+cl/2),P(x-cw/2,y+cl*.15)],fill=(150,160,172),outline=(20,20,20))      # nose to the stern, as parked
    bb=D.textbbox((0,0),nm,font=ft);D.text((P(x,y)[0]-bb[2]/2,P(x,y-17)[1]+2),nm,font=ft,fill=c)
D.line([P(-74,-285),P(74,-285)],fill=(120,200,255),width=5);D.text(P(-30,-287.5),'hangar mouth, open to the stern',font=ft,fill=(150,215,255))
D.text(P(-14,-163),'HANGAR  160 x 135 m',font=fs,fill=(255,255,255))
D.text((24,16),'Flagship floor plan with the doubled hangar (bow at the top)',font=fb,fill=(255,255,255))
for i,t in enumerate(['Hangar: 160 by 135 m, twice the old floor (white outline). The inside gun decks are gone.','Eight landing spots instead of four. Yellow = new. Craft drawn at the clear sizes the hangar already uses.','Every other room, the doors and the hellpods stay where they are.']):D.text((24,58+i*27),t,font=ft,fill=(215,220,230))
im.save('/mnt/project-files/super-heavy-weaponry/flagship/pictures/flagship-floor-plan-big-hangar-fable-1.jpg',quality=90);print(im.size)
