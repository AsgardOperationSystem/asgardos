import QtQuick
import QtQuick.Effects

// The big glass card on the top screen: bevelled light rim, lavender glass with a holographic grid and a slow
// sheen, the selection's art inside. Content crossfades + settles in when the selection changes.
Item {
    id: hero
    property var item
    property string placeholder                                      // shown when nothing is selected (tab name)
    property bool details: false                                     // Select: description + play stats instead of art
    readonly property var stats: game ? backend.playStats(game.path) : null
    function duration(s) {
        const h = Math.floor(s / 3600), m = Math.floor(s % 3600 / 60)
        return h ? h + " h " + m + " min" : m + " min"
    }
    readonly property var game: item ? item.game : null
    readonly property var ra: item && item.ra ? item.ra : null       // trophy game / achievement
    readonly property var ach: item && item.ach ? item.ach : null    // one achievement

    onItemChanged: settle.restart()
    SequentialAnimation {
        id: settle
        PropertyAction { target: content; property: "scale"; value: 0.965 }
        // from 0.75, not lower: the glass under the content is near-white, so a deep fade flashed the card pale
        PropertyAction { target: content; property: "opacity"; value: 0.75 }
        ParallelAnimation {
            NumberAnimation { target: content; property: "scale"; to: 1; duration: 260; easing.type: Easing.OutCubic }
            NumberAnimation { target: content; property: "opacity"; to: 1; duration: 200 }
        }
    }

    MultiEffect {  // soft drop shadow
        source: glass; anchors.fill: glass
        shadowEnabled: true; shadowColor: "#000000"; shadowOpacity: 0.55; shadowBlur: 1.0; shadowVerticalOffset: 14
    }
    Rectangle {  // the rim: bright top-left, dimmer bottom-right
        id: glass
        anchors.fill: parent; radius: 84
        gradient: Gradient {
            GradientStop { position: 0; color: "#f2ffffff" }
            GradientStop { position: 1; color: "#8fb9b4ff" }
        }
    }
    Rounded {
        id: face
        anchors.fill: parent; anchors.margins: 9; radius: 76
        Rectangle {
            anchors.fill: parent
            gradient: Gradient {
                GradientStop { position: 0; color: "#c8ffffff" }
                GradientStop { position: 0.55; color: "#a7d9d6ff" }
                GradientStop { position: 1; color: "#b79d93ff" }
            }
        }

        Item {
            id: content
            anchors.fill: parent
            // system: big name + count; game / jump: screenshot, cover, title, details
            Image {  // the previous art, until the new one has loaded (async: the card flashed its white glass)
                id: previous
                anchors.fill: parent; fillMode: Image.PreserveAspectCrop
                sourceSize: art.sourceSize; opacity: art.opacity
                visible: art.status !== Image.Ready && !!art.source.toString()
            }
            Image {
                id: art
                anchors.fill: parent; fillMode: Image.PreserveAspectCrop; asynchronous: true
                sourceSize: Qt.size(1150, 650)
                opacity: hero.game || hero.item && hero.item.sys && hero.item.sys.art ? 0.9 : 0.22
                source: hero.game ? (hero.game.shot || hero.game.cover) : (hero.item && hero.item.sys ? hero.item.sys.art || hero.item.sys.cover || "" : "")
                onStatusChanged: if (status === Image.Ready) previous.source = source
            }
            Rectangle {  // readable lower third over game art, and under a console's logo and count
                visible: !!hero.game || !!(hero.item && hero.item.sys && hero.item.sys.art)
                anchors.left: parent.left; anchors.right: parent.right; anchors.bottom: parent.bottom
                height: parent.height * 0.55
                gradient: Gradient {
                    GradientStop { position: 0; color: "#00101020" }
                    GradientStop { position: 1; color: "#d8101020" }
                }
            }
            Rectangle {  // the cover, or an achievement's badge
                visible: !!hero.game
                x: 56; anchors.bottom: parent.bottom; anchors.bottomMargin: 50
                width: hero.ach ? 280 : 250; height: hero.ach ? 280 : 320; radius: 22
                color: hero.ach && hero.ach.earned ? Theme.goldA : "#ffffff"
                Image {
                    anchors.fill: parent; anchors.margins: 8; fillMode: Image.PreserveAspectCrop; asynchronous: true
                    sourceSize: Qt.size(280, 320)
                    source: hero.ach ? (hero.ach.earned ? hero.ach.badge : hero.ach.badgeLocked)
                                     : hero.game ? (hero.game.cover || (hero.ra ? hero.ra.icon : "")) : ""
                }
            }
            Column {
                visible: !!hero.game
                x: 340; anchors.bottom: parent.bottom; anchors.bottomMargin: 56; spacing: 6
                width: parent.width - x - 60
                Text {
                    width: parent.width; elide: Text.ElideRight
                    font.family: Theme.font; font.pixelSize: 60; font.weight: Font.Black; color: Theme.text
                    text: hero.ach ? hero.ach.title : hero.ra ? hero.ra.title : hero.game ? hero.game.name : ""
                }
                Text {
                    width: parent.width; elide: Text.ElideRight; wrapMode: Text.WordWrap; maximumLineCount: 2
                    font.family: Theme.font; font.pixelSize: 32; font.weight: Font.Bold; color: Theme.textDim
                    text: hero.ach ? hero.ach.description
                        : hero.ra ? hero.ra.earned + " / " + hero.ra.total + " achievements  ·  " + hero.ra.points + " points"
                        : hero.game ? [hero.game.tileName || hero.game.sysName, hero.game.developer, hero.game.year].filter(s => s).join("  ·  ") : ""
                }
                Text {  // achievement: points and when it was unlocked
                    visible: !!hero.ach
                    font.family: Theme.font; font.pixelSize: 32; font.weight: Font.Black
                    color: hero.ach && hero.ach.earned ? Theme.goldA : Theme.textDim
                    text: hero.ach ? hero.ach.points + " points  ·  " + (hero.ach.earned
                          ? "Unlocked " + hero.ach.date + (hero.ach.hardcore ? "  ·  Hardcore" : "") : "Locked") : ""
                }
                Rectangle {  // trophy game: progress bar
                    visible: !!hero.ra && !hero.ach
                    width: parent.width; height: 18; radius: 9; color: "#44ffffff"
                    Rectangle {
                        height: parent.height; radius: 9
                        width: hero.ra && hero.ra.total ? parent.width * hero.ra.earned / hero.ra.total : 0
                        gradient: Gradient {
                            orientation: Gradient.Horizontal
                            GradientStop { position: 0; color: Theme.goldA }
                            GradientStop { position: 1; color: Theme.goldB }
                        }
                    }
                }
            }
            Text {
                visible: !hero.item
                anchors.centerIn: parent
                font.family: Theme.font; font.pixelSize: 132; font.weight: Font.Black; font.letterSpacing: 6
                color: "#7d74d6"; text: hero.placeholder.toUpperCase()
            }
            Column {
                visible: hero.item && hero.item.kind === "system"
                anchors.centerIn: parent; spacing: 4
                Image {  // the system's logo (white, from Art Book Next) with a soft shadow
                    id: sysLogo
                    visible: !!(hero.item && hero.item.sys && hero.item.sys.logo)
                    anchors.horizontalCenter: parent.horizontalCenter
                    width: 760; height: 230; fillMode: Image.PreserveAspectFit; smooth: true
                    sourceSize: Qt.size(1520, 0)
                    source: visible ? hero.item.sys.logo : ""
                    layer.enabled: visible
                    layer.effect: MultiEffect { shadowEnabled: true; shadowColor: "#3b3a66"; shadowBlur: 0.6; shadowOpacity: 0.8 }
                }
                Text {
                    visible: !sysLogo.visible
                    anchors.horizontalCenter: parent.horizontalCenter
                    font.family: Theme.font; font.pixelSize: 132; font.weight: Font.Black; font.letterSpacing: 6
                    color: hero.item && hero.item.sys ? Theme.ink(hero.item.sys.name) : "transparent"
                    text: hero.item && hero.item.sys ? hero.item.sys.name.toUpperCase() : ""
                }
                Text {
                    anchors.horizontalCenter: parent.horizontalCenter
                    font.family: Theme.font; font.pixelSize: 44; font.weight: Font.ExtraBold
                    color: sysLogo.visible ? Theme.text : "#3b3a66"; style: sysLogo.visible ? Text.Raised : Text.Normal; styleColor: "#80000000"
                    text: hero.item && hero.item.sys ? hero.item.sys.fullname : ""
                }
                Text {
                    anchors.horizontalCenter: parent.horizontalCenter
                    font.family: Theme.font; font.pixelSize: 32; font.weight: Font.Bold
                    color: sysLogo.visible ? Theme.textDim : "#5b5a88"; style: sysLogo.visible ? Text.Raised : Text.Normal; styleColor: "#80000000"
                    text: hero.item && hero.item.sys ? hero.item.sys.count + (hero.item.sys.count === 1 ? " game" : " games") : ""
                }
            }
        }

        // Details (Select): description and play stats over the dimmed art
        Rectangle {
            anchors.fill: parent; color: "#e6101020"
            visible: hero.details && !!hero.game && !hero.ach
            Column {
                x: 70; y: 60; width: parent.width - 140; spacing: 18
                Text {
                    width: parent.width; elide: Text.ElideRight
                    font.family: Theme.font; font.pixelSize: 52; font.weight: Font.Black; color: Theme.text
                    text: hero.game ? hero.game.name : ""
                }
                Text {
                    width: parent.width; elide: Text.ElideRight
                    font.family: Theme.font; font.pixelSize: 30; font.weight: Font.Bold; color: Theme.textDim
                    text: hero.game ? [hero.game.tileName || hero.game.sysName, hero.game.developer, hero.game.year, hero.game.genre].filter(s => s).join("  ·  ") : ""
                }
                Text {
                    width: parent.width
                    font.family: Theme.font; font.pixelSize: 30; font.weight: Font.Black; color: Theme.goldA
                    text: hero.stats && hero.stats.playtime > 0
                          ? "Played " + hero.duration(hero.stats.playtime) + "  ·  last " + new Date(hero.stats.lastPlayed * 1000).toLocaleDateString(Qt.locale(), "yyyy-MM-dd")
                          : "Not played yet"
                }
                Text {
                    width: parent.width; wrapMode: Text.WordWrap; maximumLineCount: 8; elide: Text.ElideRight
                    font.family: Theme.font; font.pixelSize: 30; font.weight: Font.Bold; color: Theme.text; lineHeight: 1.15
                    text: hero.game && hero.game.desc ? hero.game.desc : "No description scraped for this game."
                }
            }
        }

        // holographic grid
        Canvas {
            anchors.fill: parent; opacity: hero.game || hero.item && hero.item.sys && hero.item.sys.art ? 0.09 : 0.22
            Behavior on opacity { NumberAnimation { duration: Theme.fade } }
            onPaint: {
                const c = getContext("2d"); c.strokeStyle = "#ffffff"; c.lineWidth = 1.5
                for (let x = 0; x < width; x += 34) { c.beginPath(); c.moveTo(x, 0); c.lineTo(x, height); c.stroke() }
                for (let y = 0; y < height; y += 34) { c.beginPath(); c.moveTo(0, y); c.lineTo(width, y); c.stroke() }
            }
        }
        // slow diagonal sheen
        Rectangle {
            width: parent.width * 0.35; height: parent.height * 3; y: -parent.height; rotation: 22
            gradient: Gradient {
                orientation: Gradient.Horizontal
                GradientStop { position: 0; color: "#00ffffff" }
                GradientStop { position: 0.5; color: "#2effffff" }
                GradientStop { position: 1; color: "#00ffffff" }
            }
            NumberAnimation on x { from: -face.width * 0.6; to: face.width * 1.3; duration: 6500; loops: Animation.Infinite }
        }
        // inner bevel highlight
        Rectangle {
            anchors.fill: parent; radius: face.radius; color: "transparent"
            border.color: "#80ffffff"; border.width: 3
        }
    }
}
