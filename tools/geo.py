import math,json
S='/tmp/claude-0/s/625749074627/scratchpad/'
AP=dict(EHAM=dict(lat=52.3125,lon=4.7580,elev=-11),EKCH=dict(lat=55.6130,lon=12.6480,elev=17),
 EYVI=dict(lat=54.6342,lon=25.2858,elev=597),EGLL=dict(lat=51.4712,lon=-0.4610,elev=83),KJFK=dict(lat=40.6380,lon=-73.7790,elev=13),
 LFPG=dict(lat=49.0090,lon=2.5610,elev=392),LEBL=dict(lat=41.2970,lon=2.0840,elev=14),LFMN=dict(lat=43.6603,lon=7.2158,elev=12),
 LIRF=dict(lat=41.8040,lon=12.2510,elev=14),LSZH=dict(lat=47.4640,lon=8.5500,elev=1416),
 EVRA=dict(lat=56.9236,lon=23.9711,elev=34),OMDB=dict(lat=25.2528,lon=55.3644,elev=62),KLAX=dict(lat=33.9425,lon=-118.4081,elev=125),KSFO=dict(lat=37.6189,lon=-122.3750,elev=13),
 RJTT=dict(lat=35.5523,lon=139.7797,elev=35),YSSY=dict(lat=-33.9461,lon=151.1772,elev=20),WSSS=dict(lat=1.3592,lon=103.9894,elev=20),TNCM=dict(lat=18.0410,lon=-63.1089,elev=14),
 LSGS=dict(lat=46.2196,lon=7.3268,elev=1581))
def proj(a):
    A=AP[a]; kx,ky=scale(a); return lambda la,lo:((lo-A['lon'])*kx,-(la-A['lat'])*ky)
def scale(a):
    f=math.radians(AP[a]['lat']); return 111412.84*math.cos(f)-93.5*math.cos(3*f), 111132.954-559.82*math.cos(2*f)+1.175*math.cos(4*f)
R=dict(EHAM=(4.20,51.97,5.33,52.65),EKCH=(12.05,55.28,13.27,55.96))
for a,A in AP.items():
    if a not in R:
        kx,ky=scale(a); w=round(38600/kx,3); R[a]=(round(A['lon']-w,3),round(A['lat']-.34,3),round(A['lon']+w,3),round(A['lat']+.34,3))
# wide surroundings (~128 km each way) and the two continental overviews
WIDE={}
for a,A in AP.items():
    kx,ky=scale(a); WIDE[a]=(A['lon']-128000/kx,A['lat']-1.15,A['lon']+128000/kx,A['lat']+1.15)
OVER=dict(EUR=(-6.,39.,30.,58.6),USE=(-78.,37.1,-69.,44.1),USW=(-126.5,30.5,-114.5,40.5),ARA=(50.5,20.5,60.5,29.5),JPN=(134.5,31.2,145.,39.8),AUS=(146.,-38.4,156.4,-29.6),SEA=(99.,-3.6,109.,6.),CAR=(-68.,13.6,-58.,22.4))
OVER_OF=dict(KJFK='USE',KLAX='USW',KSFO='USW',OMDB='ARA',RJTT='JPN',YSSY='AUS',WSSS='SEA',TNCM='CAR')
# detailed city centres, 8.2 km square, where the centre lies outside the detailed airport map
CITY=dict(EGLL=(51.508,-.110),KJFK=(40.735,-73.990),LFPG=(48.862,2.322),LEBL=(41.4085,2.168),LIRF=(41.897,12.483),LSZH=(47.3525,8.540),EHAM=(52.373,4.9391),
 EVRA=(56.951,24.112),OMDB=(25.201,55.274),KLAX=(34.050,-118.252),KSFO=(37.784,-122.408),RJTT=(35.674,139.758),YSSY=(-33.861,151.212),WSSS=(1.286,103.855))
