import QtQuick
Rectangle {
    id: root
    width:1280;height:800
    color: "#080d0c"
    property color mint: "#00dfa2"
    property color ink: "#e1efe9"
    property color muted: "#8da9a0"
    property bool wide: width >= height*1.2 && width>=850
    property real factor: Math.min(1.32, Math.max(0.45, Math.min(height/800, width/(wide?1280:600))))
    property date now: new Date()
    property bool busy: false
    property string message: ""
    property string confirm: ""
    property int selected: sessionModel.lastIndex >= 0 ? sessionModel.lastIndex : 0
    property bool hasKb: typeof keyboard !== "undefined" && !!keyboard
    property bool caps: hasKb && !!keyboard.capsLock
    property string layoutName: hasKb && keyboard.layouts && keyboard.layouts.length>0 && keyboard.layouts[keyboard.currentLayout] ? String(keyboard.layouts[keyboard.currentLayout].shortName || "KB").toUpperCase() : "KB"
    function changeLayout(){
        if(hasKb && keyboard.layouts.length>1)
            keyboard.currentLayout=(keyboard.currentLayout+1)%keyboard.layouts.length
        secret.input.forceActiveFocus()
    }
    function submit(){
        if(busy)return
        confirm=""
        if(!account.input.text.trim()){account.input.forceActiveFocus();return}
        if(selected<0 || selected>=sessions.count){message="Select a session";return}
        busy=true;message=""
        sddm.login(account.input.text.trim(),secret.input.text,selected)
    }
    function power(op) {
        if(busy)return
        if(confirm===op) {
            confirm=""
            if(op==="Restart")sddm.reboot()
            else sddm.powerOff()
        } else {confirm=op;reset.restart()}
    }
    Timer {id:reset;interval:4300;onTriggered:root.confirm=""}
    Timer {interval:1000;running:true;repeat:true;onTriggered:root.now=new Date()}
    Connections {
        target:sddm
        function onLoginFailed(){
            root.busy=false;secret.input.clear();root.message="Login failed. Try again."
            secret.input.forceActiveFocus()
        }
        function onLoginSucceeded(){secret.input.clear()}
    }
    Component.onCompleted: {
        if(account.input.text.length)secret.input.forceActiveFocus()
        else account.input.forceActiveFocus()
    }
    Keys.onEscapePressed: {confirm="";secret.input.clear();secret.input.forceActiveFocus()}
    Canvas {
        anchors.fill:parent
        onWidthChanged:requestPaint()
        onHeightChanged:requestPaint()
        onPaint:{
            var c=getContext("2d")
            c.reset()
            var cx=width*(root.wide?0.28:0.5), cy=height*0.5
            var grad=c.createRadialGradient(cx,cy,0,cx,cy,height*0.79)
            grad.addColorStop(0,"#0b2b23");grad.addColorStop(0.64,"#081310");grad.addColorStop(1,"#080d0c")
            c.fillStyle=grad;c.fillRect(0,0,width,height)
            if(!root.wide)return
            c.save()
            c.translate(cx,cy)
            var scale=Math.min(width/1470,height/930)
            c.scale(scale,scale)
            for(var x=-600;x<400;x+=24)for(var y=-456;y<457;y+=24){
                c.fillStyle="rgba(82,192,152,"+(0.21*Math.max(0,1-Math.sqrt(x*x+y*y)/490))+")"
                c.fillRect(x,y,1.7,1.7)
            }
            function dot(x,y,col,r){
                c.beginPath();c.arc(x,y,r,0,6.2832);c.fillStyle="#091b16";c.fill()
                c.lineWidth=1.5;c.strokeStyle=col;c.stroke()
            }
            function line(a,color,w){
                c.lineJoin="round";c.lineCap="round"
                c.beginPath();c.moveTo(a[0],a[1])
                for(var j=2;j<a.length;j+=2)c.lineTo(a[j],a[j+1])
                c.lineWidth=w;c.strokeStyle=color;c.stroke()
            }
            for(var side=0;side<2;side++){
                for(var t=0;t<10;t++){
                    var xx=-95+t*23, yy=-246-(t%4)*15
                    var shade=t===4?"#31846b":"#174638"
                    line([xx-54,-187,xx-54,-208,xx,-262,xx,yy-60],shade,1.2)
                    dot(xx,yy-60,shade,3.4)
                }
                for(var n=0;n<9;n++){
                    var dx=-231-(n%3)*18,dy=-116+n*23
                    line([-390+Math.abs(4-n)*17,dy+60,dx-60,dy+60,dx,dy,-203,dy],"#153c32",1.25)
                    dot(-203,dy,n===4?"#00dfa2":"#225743",3)
                }
                c.rotate(Math.PI)
            }
            for(var i=-4;i<=4;i++){
                var off=i*7
                var path=[-176+Math.abs(i)*7,-143+off,139-2.13*off,-143+off,-139-2.13*off,143+off,176-Math.abs(i)*7,143+off]
                var col=["#266955","#408c72","#78b7a1","#a4e5d1","#00efa9","#6fe4bd","#45ad8d","#28735d","#174c3f"][i+4]
                if(i===0){line(path,"rgba(0,223,162,0.06)",22);line(path,"rgba(0,223,162,0.14)",10)}
                line(path,col,i===0?4:1.65)
                dot(path[0],path[1],col,3.1);dot(path[6],path[7],col,3.1)
            }
            line([-166,-37,-106,-37,-88,-55,-42,-55],"#398069",1.6)
            dot(-166,-37,"#66c8a6",4);dot(-42,-55,"#00dfa2",4)
            line([166,37,106,37,88,55,42,55],"#398069",1.6)
            dot(166,37,"#66c8a6",4);dot(42,55,"#00dfa2",4)
            c.restore()
        }
    }
    component Label: Text {
        font.family:"monospace";font.pixelSize:14;color:root.ink
        verticalAlignment:Text.AlignVCenter
    }
    component Action: Rectangle {
        id:act
        property string title
        property bool strong:false
        property bool quiet:false
        signal triggered()
        activeFocusOnTab:visible && enabled
        width:caption.implicitWidth+32;height:42;radius:8
        color:strong?(click.containsMouse?"#59efbd":root.mint):(click.containsMouse?"#192d26":quiet?"transparent":"#0e1916")
        border.width:strong&&!activeFocus?0:1
        border.color:activeFocus?(strong?"#edfff9":root.mint):quiet?"transparent":"#263d35"
        opacity:enabled?1:0.55
        Label {
            id:caption;anchors.centerIn:parent;text:act.title
            font.bold:act.strong;font.pixelSize:act.strong?16:14
            color:act.strong?"#062219":click.containsMouse?root.mint:root.ink
        }
        Keys.onReturnPressed:triggered()
        Keys.onEnterPressed:triggered()
        Keys.onSpacePressed:triggered()
        MouseArea {id:click;anchors.fill:parent;hoverEnabled:true;cursorShape:Qt.PointingHandCursor;onClicked:act.triggered()}
    }
    component Field: Rectangle {
        id:field
        property alias input:edit
        property bool hidden:false
        property string hint
        signal accepted()
        radius:8;color:"#0d1714";height:56;width:parent.width
        border.color:edit.activeFocus?root.mint:"#283d36"
        Label {x:18;height:parent.height;text:field.hidden?"#":">";color:edit.activeFocus?root.mint:root.muted;font.pixelSize:19}
        Label {x:48;height:parent.height;text:field.hint;color:"#829e94";visible:edit.text.length===0;font.pixelSize:16}
        TextInput {
            id:edit;x:48;width:parent.width-66;height:parent.height
            font.family:"monospace";font.pixelSize:17;color:root.ink;clip:true
            selectionColor:"#16674f";selectedTextColor:"white"
            verticalAlignment:TextInput.AlignVCenter
            activeFocusOnTab:true;readOnly:root.busy
            echoMode:field.hidden?TextInput.Password:TextInput.Normal
            inputMethodHints:field.hidden?Qt.ImhHiddenText|Qt.ImhSensitiveData|Qt.ImhNoPredictiveText:Qt.ImhNoAutoUppercase
            onAccepted:field.accepted()
            onTextEdited:{root.message="";root.confirm=""}
        }
    }
    Item {
        width:root.width/root.factor;height:root.height/root.factor
        scale:root.factor;anchors.centerIn:parent
        Label {x:48;y:37;text:"< Z />";color:root.mint;font.pixelSize:21;font.bold:true}
        Label {x:146;y:41;text:"VOID LINUX";font.letterSpacing:2.6;font.pixelSize:14;color:root.muted}
        Label {anchors.right:parent.right;anchors.rightMargin:48;y:41;text:"host  /  "+sddm.hostName;color:root.muted;visible:root.wide}
        Item {
            id:form;width:400;height:490
            x:parent.width*(root.wide?0.74:0.5)-width/2
            anchors.verticalCenter:parent.verticalCenter
            Label {y:0;height:102;text:Qt.formatTime(root.now,"HH:mm");font.pixelSize:84;font.letterSpacing:-5}
            Label {y:108;text:Qt.locale("en_US").toString(root.now,"dddd, dd MMMM yyyy");font.pixelSize:16;color:root.muted}
            Rectangle {y:161;width:parent.width;height:1;color:"#21372f"}
            Rectangle {y:161;width:48;height:2;color:root.mint}
            Label {y:191;text:"SIGN IN";font.letterSpacing:2.2;font.pixelSize:13;color:root.mint}
            Label {y:189;anchors.right:parent.right;text:root.caps?"Caps Lock":"";color:"#ffcb6b"}
            Field {id:account;y:220;hint:"Username";input.text:userModel.lastUser||"";onAccepted:secret.input.forceActiveFocus()}
            Field {id:secret;y:288;hint:"Password";hidden:true;onAccepted:root.submit()}
            Action {y:364;width:parent.width;height:54;title:root.busy?"Signing in…":"Sign in   →";strong:true;enabled:!root.busy;onTriggered:root.submit()}
            Label {y:427;color:"#ff8297";text:root.message}
            Repeater {
                id:sessions;model:sessionModel
                delegate:Item {visible:false;property string sessionName:model.name}
            }
            Label {y:460;height:34;text:"Session";color:root.muted}
            Action {
                id:choose;y:456;height:42;anchors.right:parent.right
                title:sessions.count>0 && sessions.itemAt(root.selected)?sessions.itemAt(root.selected).sessionName+"   ⇄":"No session"
                onTriggered:{if(sessions.count>0)root.selected=(root.selected+1)%sessions.count;secret.input.forceActiveFocus()}
                enabled:!root.busy && sessions.count>0
            }
        }
        Action {x:32;y:parent.height-78;quiet:true;title:root.layoutName;visible:root.hasKb;onTriggered:root.changeLayout()}
        Row {
            anchors.right:parent.right;anchors.rightMargin:32;y:parent.height-78;spacing:6
            Action {quiet:true;visible:sddm.canReboot;title:root.confirm==="Restart"?"Confirm restart":"Restart";onTriggered:root.power("Restart")}
            Action {quiet:true;visible:sddm.canPowerOff;title:root.confirm==="Off"?"Confirm off":"Power off";onTriggered:root.power("Off")}
        }
    }
}
