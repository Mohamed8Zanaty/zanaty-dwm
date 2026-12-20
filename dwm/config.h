#include <X11/XF86keysym.h>
/* See LICENSE file for copyright and license details. */

/* appearance */
static const unsigned int borderpx  = 2;        /* border pixel of windows */
static const unsigned int snap      = 32;       /* snap pixel */
static const int showbar            = 1;        /* 0 means no bar */
static const int topbar             = 1;        /* 0 means bottom bar */
static const char *fonts[]          = { "JetBrainsMono Nerd Font:size=12" };
static const char dmenufont[]       = "JetBrainsMono Nerd Font:size=12";
static const char col_gray1[]       = "#080D0C";
static const char col_gray2[]       = "#24332F";
static const char col_gray3[]       = "#D4E5DF";
static const char col_gray4[]       = "#080D0C";
static const char col_cyan[]        = "#00DFA2";
static const char *colors[][3]      = {
	/*               fg         bg         border   */
	[SchemeNorm] = { col_gray3, col_gray1, col_gray2 },
	[SchemeSel]  = { col_gray4, col_cyan,  col_cyan  },
};

/* tagging */
static const char *tags[] = { "  ", "  ", "  ", "  ", "  ", "  ", "  ", "  ", "  " };

static const Rule rules[] = {
	/* xprop(1):
	 *	WM_CLASS(STRING) = instance, class
	 *	WM_NAME(STRING) = title
	 */
	/* class      instance    title       tags mask     isfloating   monitor */
	{ "Gimp",     NULL,       NULL,       0,            1,           -1 },
    /* Emerald routes */
    { "VSCodium", NULL, NULL, 1U << 1, 0, -1 },
    { "vscodium", NULL, NULL, 1U << 1, 0, -1 },
    { "Codium", NULL, NULL, 1U << 1, 0, -1 },
    { "codium", NULL, NULL, 1U << 1, 0, -1 },
    { "firefox", NULL, NULL, 1U << 2, 0, -1 },
    { "Firefox", NULL, NULL, 1U << 2, 0, -1 },
    { "dolphin", NULL, NULL, 1U << 3, 0, -1 },
    { "Dolphin", NULL, NULL, 1U << 3, 0, -1 },
    { "Xournalpp", NULL, NULL, 1U << 4, 0, -1 },
    { "xournalpp", NULL, NULL, 1U << 4, 0, -1 },
    { "Xournal++", NULL, NULL, 1U << 4, 0, -1 },
    { "okular", NULL, NULL, 1U << 4, 0, -1 },
    { "Okular", NULL, NULL, 1U << 4, 0, -1 },
    { "TelegramDesktop", NULL, NULL, 1U << 5, 0, -1 },
    { "telegram-desktop", NULL, NULL, 1U << 5, 0, -1 },
    { "TelegramDesktopApp", NULL, NULL, 1U << 5, 0, -1 },
    { "mpv", NULL, NULL, 1U << 6, 0, -1 },
    { "com.obsproject.Studio", NULL, NULL, 1U << 6, 0, -1 },
    { "obs-studio", NULL, NULL, 1U << 6, 0, -1 },
    { "Virt-manager", NULL, NULL, 1U << 7, 0, -1 },
    { "virt-manager", NULL, NULL, 1U << 7, 0, -1 },
    { "Virt-viewer", NULL, NULL, 1U << 7, 0, -1 },
    { "virt-viewer", NULL, NULL, 1U << 7, 0, -1 },
    { "Remote-viewer", NULL, NULL, 1U << 7, 0, -1 },
    { "remote-viewer", NULL, NULL, 1U << 7, 0, -1 },
    { "systemsettings", NULL, NULL, 1U << 8, 0, -1 },
    { "Systemsettings", NULL, NULL, 1U << 8, 0, -1 },
    { "Pavucontrol", NULL, NULL, 1U << 8, 0, -1 },
    { "pavucontrol", NULL, NULL, 1U << 8, 0, -1 },
    /* End Emerald routes */
};

/* layout(s) */
static const float mfact     = 0.55; /* factor of master area size [0.05..0.95] */
static const int nmaster     = 1;    /* number of clients in master area */
static const int resizehints = 0;    /* 1 means respect size hints in tiled resizals */
static const int lockfullscreen = 1; /* 1 will force focus on the fullscreen window */
static const int refreshrate = 120;  /* refresh rate (per second) for client move/resize */

static const Layout layouts[] = {
	/* symbol     arrange function */
	{ "[]=",      tile },    /* first entry is default */
	{ "><>",      NULL },    /* no layout function means floating behavior */
	{ "[M]",      monocle },
};

/* key definitions */
#define MODKEY Mod4Mask
#define TAGKEYS(KEY,TAG) \
	{ MODKEY,                       KEY,      view,           {.ui = 1 << TAG} }, \
	{ MODKEY|ControlMask,           KEY,      toggleview,     {.ui = 1 << TAG} }, \
	{ MODKEY|ShiftMask,             KEY,      tag,            {.ui = 1 << TAG} }, \
	{ MODKEY|ControlMask|ShiftMask, KEY,      toggletag,      {.ui = 1 << TAG} },

/* helper for spawning shell commands in the pre dwm-5.0 fashion */
#define SHCMD(cmd) { .v = (const char*[]){ "/bin/sh", "-c", cmd, NULL } }

/* commands */
static char dmenumon[2] = "0"; /* component of dmenucmd, manipulated in spawn() */
static const char *dmenucmd[] = { "dmenu_run", "-m", dmenumon, "-fn", dmenufont, "-nb", col_gray1, "-nf", col_gray3, "-sb", col_cyan, "-sf", col_gray4, NULL };
static const char *termcmd[] = { "/bin/sh", "-c", "exec alacritty --config-file \"$HOME/Projects/zanaty-dwm/config/alacritty/alacritty.toml\"", NULL };

static void emerald_codium(const Arg *arg)
{
    const Arg dest = { .ui = 1U << 1 };
    if (!(selmon->tagset[selmon->seltags] & dest.ui)) view(&dest);
    spawn(arg);
}

static void emerald_firefox(const Arg *arg)
{
    const Arg dest = { .ui = 1U << 2 };
    if (!(selmon->tagset[selmon->seltags] & dest.ui)) view(&dest);
    spawn(arg);
}

static void emerald_dolphin(const Arg *arg)
{
    const Arg dest = { .ui = 1U << 3 };
    if (!(selmon->tagset[selmon->seltags] & dest.ui)) view(&dest);
    spawn(arg);
}

static const Key keys[] = {
    { MODKEY, XK_p, spawn, SHCMD("exec ~/Projects/zanaty-dwm/scripts/emerald-displays.py") },
    { MODKEY|ShiftMask, XK_w, spawn, SHCMD("exec ~/Projects/zanaty-dwm/scripts/emerald-wallpaper.py") },
    { MODKEY, XK_F1, spawn, SHCMD("exec ~/Projects/zanaty-dwm/scripts/emerald-keys.py") },
    { MODKEY|ShiftMask, XK_n, spawn, SHCMD("exec ~/Projects/zanaty-dwm/scripts/emerald-notifications.py") },
    { MODKEY, XK_a, spawn, SHCMD("exec ~/Projects/zanaty-dwm/scripts/emerald-quick.py") },
    { Mod1Mask, XK_Tab, emeraldswitch, {0} },
    { MODKEY, XK_s, emeraldtoggle, {0} },
    { MODKEY|ShiftMask, XK_b, spawn, SHCMD("~/Projects/zanaty-dwm/scripts/emerald-bluetooth.py") },
    { MODKEY, XK_n, spawn, SHCMD("~/Projects/zanaty-dwm/scripts/emerald-network.py") },
    { MODKEY|ShiftMask, XK_v, spawn, SHCMD("~/Projects/zanaty-dwm/scripts/clipboard.sh") },
    /* Zanaty power menu */
    { MODKEY, XK_x, spawn, SHCMD("~/Projects/zanaty-dwm/scripts/power.sh") },
    { MODKEY|ShiftMask, XK_l, spawn, SHCMD("~/Projects/zanaty-dwm/scripts/power.sh lock") },
    /* Volume Controls */
    { 0, XF86XK_AudioRaiseVolume, spawn, SHCMD("~/Projects/zanaty-dwm/scripts/media.sh vol-up") },
    { 0, XF86XK_AudioLowerVolume, spawn, SHCMD("~/Projects/zanaty-dwm/scripts/media.sh vol-down") },
    { 0, XF86XK_AudioMute, spawn, SHCMD("~/Projects/zanaty-dwm/scripts/media.sh mute") },
    { 0, XF86XK_AudioMicMute, spawn, SHCMD("~/Projects/zanaty-dwm/scripts/media.sh mic") },
    /* Brightness Controls */
    { 0, XF86XK_MonBrightnessUp, spawn, SHCMD("~/Projects/zanaty-dwm/scripts/media.sh bright-up") },
    { 0, XF86XK_MonBrightnessDown, spawn, SHCMD("~/Projects/zanaty-dwm/scripts/media.sh bright-down") },
    /* Media Controls */
    { 0, XF86XK_AudioPlay, spawn, SHCMD("playerctl play-pause") },
    { 0, XF86XK_AudioNext, spawn, SHCMD("playerctl next") },
    { 0, XF86XK_AudioPrev, spawn, SHCMD("playerctl previous") },
    { 0, XK_Print, spawn, SHCMD("flameshot gui") },
    { ShiftMask, XK_Print, spawn, SHCMD("flameshot full -p ~/Pictures/Screenshots") },
    { MODKEY|ShiftMask, XK_s, spawn, SHCMD("flameshot gui") },
    { MODKEY, XK_e, emerald_dolphin, SHCMD("dolphin") },
    { MODKEY, XK_w, emerald_firefox, SHCMD("firefox") },
    { MODKEY, XK_v, emerald_codium, SHCMD("codium") },
	/* modifier                     key        function        argument */
    { MODKEY, XK_d, spawn, SHCMD("rofi -show drun -show-icons -icon-theme Papirus-Dark -display-drun ❯_ -theme ~/Projects/zanaty-dwm/config/rofi/emerald.rasi") },
    { MODKEY, XK_r, spawn, SHCMD("rofi -show run -terminal alacritty -display-run ❯_ -theme ~/Projects/zanaty-dwm/config/rofi/emerald.rasi") },
	{ MODKEY,             XK_Return, spawn,          {.v = termcmd } },
	{ MODKEY,                       XK_b,      togglebar,      {0} },
	{ MODKEY,                       XK_j,      focusstack,     {.i = +1 } },
	{ MODKEY,                       XK_k,      focusstack,     {.i = -1 } },
	{ MODKEY,                       XK_i,      incnmaster,     {.i = +1 } },
	{ MODKEY,                       XK_o,      incnmaster,     {.i = -1 } },
	{ MODKEY,                       XK_h,      setmfact,       {.f = -0.05} },
	{ MODKEY,                       XK_l,      setmfact,       {.f = +0.05} },
	{ MODKEY|ShiftMask,                       XK_Return, zoom,           {0} },
	{ MODKEY,                       XK_Tab,    view,           {0} },
	{ MODKEY,             XK_q,      killclient,     {0} },
	{ MODKEY,                       XK_t,      setlayout,      {.v = &layouts[0]} },
	{ MODKEY,                       XK_f,      setlayout,      {.v = &layouts[1]} },
	{ MODKEY,                       XK_m,      setlayout,      {.v = &layouts[2]} },
	{ MODKEY,                       XK_space,  setlayout,      {0} },
	{ MODKEY|ShiftMask,             XK_space,  togglefloating, {0} },
	{ MODKEY,                       XK_0,      view,           {.ui = ~0 } },
	{ MODKEY|ShiftMask,             XK_0,      tag,            {.ui = ~0 } },
	{ MODKEY,                       XK_comma,  focusmon,       {.i = -1 } },
	{ MODKEY,                       XK_period, focusmon,       {.i = +1 } },
	{ MODKEY|ShiftMask,             XK_comma,  tagmon,         {.i = -1 } },
	{ MODKEY|ShiftMask,             XK_period, tagmon,         {.i = +1 } },
	TAGKEYS(                        XK_1,                      0)
	TAGKEYS(                        XK_2,                      1)
	TAGKEYS(                        XK_3,                      2)
	TAGKEYS(                        XK_4,                      3)
	TAGKEYS(                        XK_5,                      4)
	TAGKEYS(                        XK_6,                      5)
	TAGKEYS(                        XK_7,                      6)
	TAGKEYS(                        XK_8,                      7)
	TAGKEYS(                        XK_9,                      8)
	{ MODKEY|ShiftMask,             XK_q,      quit,           {0} },
};

/* button definitions */
/* click can be ClkTagBar, ClkLtSymbol, ClkStatusText, ClkWinTitle, ClkClientWin, or ClkRootWin */
static const Button buttons[] = {
	/* click                event mask      button          function        argument */
	{ ClkLtSymbol,          0,              Button1,        setlayout,      {0} },
	{ ClkLtSymbol,          0,              Button3,        setlayout,      {.v = &layouts[2]} },
	{ ClkWinTitle,          0,              Button2,        zoom,           {0} },
	{ ClkStatusText,        0,              Button2,        spawn,          {.v = termcmd } },
	{ ClkClientWin,         MODKEY,         Button1,        movemouse,      {0} },
	{ ClkClientWin,         MODKEY,         Button2,        togglefloating, {0} },
	{ ClkClientWin,         MODKEY,         Button3,        resizemouse,    {0} },
	{ ClkTagBar,            0,              Button1,        view,           {0} },
	{ ClkTagBar,            0,              Button3,        toggleview,     {0} },
	{ ClkTagBar,            MODKEY,         Button1,        tag,            {0} },
	{ ClkTagBar,            MODKEY,         Button3,        toggletag,      {0} },
};

