
#include <X11/extensions/XInput2.h>
#include <math.h>
static int em_opcode, em_source = -1;
static int em_grab(void) {
    int major=2,minor=4,b,e,n=0,i,master=-1;
    unsigned char bits[XIMaskLen(XI_GestureSwipeEnd)]={0};
    XIEventMask mask={0,sizeof bits,bits};
    XIGrabModifiers mod={ (int)XIAnyModifier,0 };
    XIDeviceInfo *dev;
    if (!XQueryExtension(dpy,"XInputExtension",&em_opcode,&b,&e) ||
        XIQueryVersion(dpy,&major,&minor)!=Success || major<2 || (major==2 && minor<4)) return 0;
    dev=XIQueryDevice(dpy,XIAllDevices,&n);
    if (!dev) return 0;
    for(i=0;i<n;i++)
        if(dev[i].use==XISlavePointer && dev[i].enabled &&
           !strcmp(dev[i].name,"DELL0949:00 04F3:30CB Touchpad")) {
            em_source=dev[i].deviceid;
            master=dev[i].attachment;
        }
    XIFreeDeviceInfo(dev);
    if(master<0) return 0;
    mask.deviceid=master;
    XISetMask(bits,XI_GestureSwipeBegin);
    XISetMask(bits,XI_GestureSwipeUpdate);
    XISetMask(bits,XI_GestureSwipeEnd);
    return XIGrabSwipeGestureBegin(dpy,master,root,XIGrabModeAsync,XIGrabModeAsync,
        False,&mask,1,&mod)==0 && mod.status==0;
}
static int em_direction(double x,double y) {
    if(fabs(x)>=55 && fabs(x)>1.3*fabs(y)) return x<0 ? 0:1;
    if(fabs(y)>=55 && fabs(y)>1.3*fabs(x)) return y<0 ? 2:3;
    return -1;
}
static void em_dispatch(int fingers,int dir) {
#ifdef EM_TEST
    const char *names[]={"left","right","up","down"};
    printf("%d %s\n",fingers,names[dir]);
    fflush(stdout);
#else
    unsigned int i;
    KeySym sym;
    unsigned int mod=MODKEY;
    if(fingers==3 && dir<2){
        int k=0, count=(int)LENGTH(tags);
        unsigned int selected=selmon->tagset[selmon->seltags];
        Arg a={0};
        while(k<count && !(selected & (1u<<k))) ++k;
        if(k==count) return;
        a.ui=1u<<((k+count+(dir?1:-1))%count);
        view(&a);
        return;
    }
    if(fingers==3){
        sym=dir==2?XK_Tab:XK_s;
        if(dir==2) mod=Mod1Mask;
    } else {
        const KeySym ops[]={XK_v,XK_n,XK_d,XK_a};
        sym=ops[dir];
        if(dir<2) mod|=ShiftMask;
    }
    for(i=0;i<LENGTH(keys);i++)
        if(keys[i].keysym==sym && keys[i].mod==mod && keys[i].func){
            keys[i].func(&keys[i].arg);
            return;
        }
#endif
}
static void em_swipe(XEvent *event) {
    XGenericEventCookie *p=&event->xcookie;
    XIGestureSwipeEvent *g;
    static double x,y;
    static int fingers;
    int dir=-1,f=0;
    if(p->extension!=em_opcode || p->evtype<XI_GestureSwipeBegin ||
        p->evtype>XI_GestureSwipeEnd || !XGetEventData(dpy,p)) return;
    g=p->data;
    if(g && g->sourceid==em_source) {
        if(p->evtype==XI_GestureSwipeBegin) {
            x=y=0; fingers=g->detail;
        } else if(p->evtype==XI_GestureSwipeUpdate) {
            x+=g->delta_x; y+=g->delta_y;
        } else {
            f=fingers; fingers=0;
            if(!(g->flags & XIGestureSwipeEventCancelled)) dir=em_direction(x,y);
        }
    }
    XFreeEventData(dpy,p);
    if(dir>=0 && (f==3 || f==4)) em_dispatch(f,dir);
}
