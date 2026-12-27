"""Two lit sets. The same floor plane supports each unmodified GLB."""
from interior import *
from pathlib import Path
def roomday(s):
    for i in range(-3,4):
        for j in range(-2,3):
            s.box([i*842+((j%2)-.5)*234,j*628,-43],[840,626,86],stone*s.r.uniform(.81,1.11),ROCK,.023,n=3)
    for i in range(-3,4):
        for j in range(5):
            s.box([i*715+.5*(j%2)*715,1321,149+j*300],[713,173,298],stone*s.r.uniform(.8,1.23),ROCK,.074,n=3)
    for x in (-986,1001):
        s.pot([(0,0),(166,0),(165,104),(142,123),(142,142),(114,176),(93,1943),(96,2001),(0,2010)],
               stone,ROCK,n=31,l=12,o=(x,1042,0),wear=.126)
    s.box([0,1124,2050],[4500,343,192],wood)
    for j in range(13):s.box([-1994+j*324,371,2226],[61,1779,132],wood)
def rooms(s):
    for j in range(-6,7):
        s.box([0,j*264,-22],[4568,262,44],wood*s.r.uniform(.673,1.26),WOOD,.031,n=4)
    for j in range(7):
        for i in range(-4,5):
            s.box([i*526+j%2*169,943,140+282*j],[524,148,280],stone*.56*s.r.uniform(.65,1.167),ROCK,.07,n=3)
    for x in [-1120,1484]:s.box([x,835,722],[112,141,1444],walnut,WOOD)
def perspective(i):
    low={2,3,4,5,7,8,11,17,19,20,21,22,30,31,32,39,46,47,48,55,56,57,58,60,61,67,68,69,71,72,73,74,75,76,79,80,82,84,88,97,99}
    elev=.389 if i in low else .786
    if i in {17,30,47,60,73}:elev=.231
    if i in {1,8,10,12,13,14,15,16,19,31,62,66,67,74}:elev=.595
    if i in {42,45,50,52,53,62,63,64,77,78,85,87,88,92,93,95,96}:elev=1.079
    angle={8:-1.12,10:-1.15,13:-1.167,14:-.98,15:-.88,16:-.784,19:-1.23,
           22:-1.131,31:-1.15,34:-1.292,39:-1.275,47:-1.21,55:-1.182,60:-1.218,66:-1.022,67:-1.045,
           72:-1.025,73:-1.282,75:-1.14,84:-1.127,91:-1.29,100:-1.121}.get(i,-1.379)
    if i==84:elev=.991
    return angle,elev
def frame(i,night,w=592,h=410,aa=3,ao=7,file=None,before=False):
    reset()
    p=place(i,file=file)
    if i==71:
        # Rest the umbrella on its rim and handle instead of on the ferrule.
        theta=2.37
        tilt=V([[cos(theta),0,sin(theta)],Y,[-sin(theta),0,cos(theta)]])
        lower=(p@tilt)[:,2].min()
        reset()
        p=place(i,file=file,axes=tilt,o=-lower*Z)
    angle,elev=perspective(i)
    if i==25 and before:elev=.41
    eye,at,fov,span=framing(p,angle,elev,w/h,.826)
    decor=Shape(0,seed=71)
    if night:rooms(decor)
    else:roomday(decor)
    # Normalize the set for each study, keeping the object's physical geometry.
    u=max(.098,span)
    for chunks in decor.groups.values():
        for v,f in chunks:v[:,:3]*=u
    add_set(decor)
    lamps=[at+u*V([-.63,-.484,.671]),at+u*V([.522,.49,.467]),at+u*V([.437,-.623,.149])]
    return shoot(eye,at,fov,span,w,h,2 if night else 1,lamps,aa,ao,1.227 if night else .697)
if __name__=='__main__':
    for i in map(int,sys.argv[1:]):
        for n in range(2):
            save('s%d_%02d'%(n,i),frame(i,n,464,322,2,5))

def courtyard(w=1520,aa=5,ao=11):
    reset()
    s=Shape(0,seed=71)
    roomday(s)
    # Outside the colonnade: low parapet, a woven awning and an open crossing.
    s.box([0,1494,748],[5623,83,1496],stone*.457,ROCK,.01,n=3)
    s.box([-1688,1156,742],[596,368,1484],stone*.78,ROCK,.027,n=4)
    for i in range(6):
        s.box([-1510,773-412*i,352],[308,409,704],stone*.949,ROCK,.081)
    for i in range(9):
        x=-1319+i*221
        s.box([x,1347,1513],[218,239,47],stone*.859,ROCK)
    add_set(s)
    def put(i,x,y,z=0.,a=0.,file=None):
        return place(i,[x,y,z],a,file=file)[:,2].max()
    z=put(20,.012,.067)
    put(12,-.143,.063,z)
    put(13,.074,.023,z,.384)
    put(41,.189,.136,z,.564)
    put(9,.178,-.035,z,.181)
    put(21,-.509,-.042,a=-.434)
    put(4,-.471,.518,a=.269)
    put(4,-.799,.578,a=-.632,file=ROOT/'work/choice_4_3.glb')
    put(32,-.153,.543,a=.229)
    put(3,-.129,-.286)
    put(10,.169,-.293,a=-.253)
    put(19,.631,.266,a=-.273)
    put(44,.018,.877,a=.028)
    put(29,.69,-.275,a=.302)
    put(22,.412,-.166,a=.376)
    put(74,-1.112,.207)
    put(74,1.053,.396)
    put(47,1.413,.643,a=-.465)
    return shoot([.894,-2.291,1.088],[-.049,.18,.398],54,1.44,w,w*5//8,1,(),aa,ao,.758)
