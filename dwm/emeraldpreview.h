/* Emerald: per-monitor X server pixmaps, no files, no focus grabs. */
#include <poll.h>
#include <time.h>
#include <X11/extensions/Xrender.h>
#include <X11/extensions/shape.h>
enum { EpW=320, EpH=180, EpDelay=200 };
static Window epwin, epbar;
static int epindex=-1, epleft, epready=-1;
static long long epdue;
static long long epclock(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC,&t);
    return 1000LL*t.tv_sec+t.tv_nsec/1000000;
}
static void ephide(void) {
    epdue=0; epindex=-1; epbar=None;
    if (epwin) { XDestroyWindow(dpy,epwin); epwin=None; }
}
static void epclear(Monitor *m) {
    unsigned int i;
    if (epbar==m->barwin) ephide();
    for (i=0;i<LENGTH(tags);i++) {
        if (m->epcache[i]) XFreePixmap(dpy,m->epcache[i]);
        m->epcache[i]=None;
    }
}
static unsigned long epclients(Monitor *m, unsigned int i) {
    Client *c;
    unsigned long h=0;
    for(c=m->clients;c;c=c->next)
        if(c->tags & (1U<<i)) h=(h*16777619UL)^c->win;
    return h;
}
static void epcapture(Monitor *m) {
    unsigned int i,mask=m->tagset[m->seltags] & TAGMASK;
    int screen=DefaultScreen(dpy),a,b;
    XRenderPictFormat *fmt;
    XRenderPictureAttributes pa={0};
    Picture src,dst;
    XTransform tr={0};
    ephide();
    if(!mask || (mask & (mask-1)) || m->ww<1 || m->wh<1) return;
    for(i=0;i<LENGTH(tags) && mask!=(1U<<i);i++) {}
    if(i>=LENGTH(tags))return;
    if(epready<0)epready=XRenderQueryExtension(dpy,&a,&b);
    if(!epready)return;
    m->epsig[i]=epclients(m,i);
    if(!m->epsig[i]) {
        if(m->epcache[i])XFreePixmap(dpy,m->epcache[i]);
        m->epcache[i]=None;return;
    }
    fmt=XRenderFindVisualFormat(dpy,DefaultVisual(dpy,screen));
    if(!fmt)return;
    if(!m->epcache[i])m->epcache[i]=XCreatePixmap(dpy,root,EpW,EpH,DefaultDepth(dpy,screen));
    pa.subwindow_mode=IncludeInferiors;
    src=XRenderCreatePicture(dpy,root,fmt,CPSubwindowMode,&pa);
    dst=XRenderCreatePicture(dpy,m->epcache[i],fmt,0,NULL);
    tr.matrix[0][0]=XDoubleToFixed((double)m->ww/EpW);
    tr.matrix[1][1]=XDoubleToFixed((double)m->wh/EpH);
    tr.matrix[0][2]=XDoubleToFixed((double)m->wx);
    tr.matrix[1][2]=XDoubleToFixed((double)m->wy);
    tr.matrix[2][2]=XDoubleToFixed(1.0);
    XRenderSetPictureTransform(dpy,src,&tr);
    XRenderSetPictureFilter(dpy,src,FilterBilinear,NULL,0);
    XRenderComposite(dpy,PictOpSrc,src,None,dst,0,0,0,0,0,0,EpW,EpH);
    XRenderFreePicture(dpy,src); XRenderFreePicture(dpy,dst);
}
static int epinset(int row) {
    static const int cuts[]={8,6,4,3,2,2,1,1};
    return row<8 ? cuts[row] : 0;
}
static void epshow(Monitor *m,int i,int left) {
    XSetWindowAttributes wa={0};
    XRectangle lines[EpH];
    int y,x,a,b;
    unsigned long sig=epclients(m,i);
    Pixmap bg;
    GC gc;
    char msg[64];
    if(m->mw<EpW || m->wh<EpH+10 || !m->showbar)return;
    if((m->tagset[m->seltags]&TAGMASK)==(1U<<i))epcapture(m);
    epbar=m->barwin; epindex=i;
    x=MAX(m->mx,MIN(m->mx+m->mw-EpW,m->wx+left));
    y=m->topbar ? m->by+bh+6 : m->by-EpH-6;
    bg=XCreatePixmap(dpy,root,EpW,EpH,DefaultDepth(dpy,DefaultScreen(dpy)));
    gc=XCreateGC(dpy,bg,0,NULL);
    XSetForeground(dpy,gc,0x080d0c);
    XFillRectangle(dpy,bg,gc,0,0,EpW,EpH);
    if(sig && sig==m->epsig[i] && m->epcache[i])
        XCopyArea(dpy,m->epcache[i],bg,gc,0,0,EpW,EpH,0,0);
    else {
        snprintf(msg,sizeof msg,"Workspace %d   /   %s",i+1,sig?"Visit to preview":"Empty");
        XSetForeground(dpy,gc,0xd4e5df);
        XDrawString(dpy,bg,gc,EpW/2-3*(int)strlen(msg),EpH/2+4,msg,(int)strlen(msg));
    }
    XSetForeground(dpy,gc,0x00dfa2);
    for(a=0;a<EpH;a++) {
        int r=MIN(a,EpH-1-a),cut=epinset(r);
        int edge=r<2 ? EpW/2 : 2+epinset(r-2);
        lines[a]=(XRectangle){cut,a,EpW-2*cut,1};
        XDrawLine(dpy,bg,gc,cut,a,edge-1,a);
        XDrawLine(dpy,bg,gc,EpW-edge,a,EpW-1-cut,a);
    }
    XFreeGC(dpy,gc);
    wa.override_redirect=True;wa.background_pixmap=bg;
    epwin=XCreateWindow(dpy,root,x,y,EpW,EpH,0,CopyFromParent,InputOutput,
        CopyFromParent,CWOverrideRedirect|CWBackPixmap,&wa);
    if(XShapeQueryExtension(dpy,&a,&b)){
        XShapeCombineRectangles(dpy,epwin,ShapeBounding,0,0,lines,EpH,ShapeSet,YXBanded);
        XShapeCombineRectangles(dpy,epwin,ShapeInput,0,0,NULL,0,ShapeSet,Unsorted);
    }
    XFreePixmap(dpy,bg);
    XMapRaised(dpy,epwin);XFlush(dpy);
}
static int ephit(int x,int *left) {
    unsigned int i;
    int w;
    *left=0;
    if(x<0)return -1;
    for(i=0;i<LENGTH(tags);i++){
        w=(int)TEXTW(tags[i]);
        if(x<*left+w)return (int)i;
        *left+=w;
    }
    return -1;
}
static void epwatch(Monitor *m) {
    XWindowAttributes a;
    if(XGetWindowAttributes(dpy,m->barwin,&a))
        XSelectInput(dpy,m->barwin,a.your_event_mask|PointerMotionMask|LeaveWindowMask|EnterWindowMask);
}
static void eptimeout(void) {
    Monitor *m;
    Window r,ch;
    int rx,ry,x,y,left;
    unsigned int state;
    epdue=0;
    for(m=mons;m;m=m->next)if(m->barwin==epbar)break;
    if(m && XQueryPointer(dpy,epbar,&r,&ch,&rx,&ry,&x,&y,&state)
       && y>=0 && y<bh && ephit(x,&left)==epindex)
        epshow(m,epindex,epleft);
    else ephide();
}
static int epnext(Display *display,XEvent *ev) {
    Monitor *m;
    int idx,left,x;
    while(epdue){
        long long wait=epdue-epclock();
        struct pollfd fd={ConnectionNumber(display),POLLIN,0};
        if(wait<=0){eptimeout();break;}
        if(XPending(display))break;
        if(poll(&fd,1,(int)wait)<0 && errno!=EINTR){ephide();break;}
    }
    XNextEvent(display,ev);
    if(ev->type==MotionNotify || ev->type==EnterNotify){
        for(m=mons;m;m=m->next)if(m->barwin==ev->xany.window)break;
        x=ev->type==MotionNotify ? ev->xmotion.x : ev->xcrossing.x;
        idx=m ? ephit(x,&left) : -1;
        if(idx<0) {if(epbar)ephide();}
        else if(epbar!=m->barwin || idx!=epindex){
            ephide();epbar=m->barwin;epindex=idx;epleft=left;epdue=epclock()+EpDelay;
        }
    } else if(epbar && ((ev->type==LeaveNotify && ev->xany.window==epbar) ||
       ev->type==ButtonPress || ev->type==KeyPress || ev->type==GenericEvent ||
       ev->type==MapRequest || (ev->type==ConfigureNotify && ev->xany.window==root && ev->xconfigure.window==root)))
        ephide();
    return 0;
}
