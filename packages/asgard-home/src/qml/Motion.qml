import QtQuick
import QtQuick.Window

// Motion Clarity Test (asgard-home --motion, Tools > Motion Clarity Test): a red ball falls from the top of the top screen,
// crosses the hinge onto the bottom screen, bounces off its bottom edge and climbs back, forever. Both screens show one
// tall track: the top screen's 1080 rows, the hinge (the ball is hidden there), then the bottom screen's 1080 rows. The
// ball's place comes from the time each frame, so a slow frame shows as a jump, never as a slowdown.
//   d-pad up/down  faster / slower    A (or a tap)  pause    Quit from the in-game menu
QtObject {
    id: app
    readonly property int screenH: 1080
    readonly property int hinge: 280                  // track rows between the screens, about the hinge's height
    readonly property int ball: 110
    readonly property int travel: 2 * screenH + hinge - ball   // the ball's top edge runs 0..travel
    readonly property var speeds: [480, 960, 1440, 1920, 2880, 3840]   // track pixels per second
    property int speedIdx: 2
    readonly property int speed: speeds[speedIdx]
    property bool paused: false
    property real dist: 0                             // distance run, modulo a full round trip
    readonly property real pos: dist <= travel ? dist : 2 * travel - dist   // the ball's top on the track
    readonly property real topY: pos                  // in the top screen's rows
    readonly property real bottomY: pos - screenH - hinge   // in the bottom screen's rows

    function hz(rate) { return rate > 0 ? Math.round(rate) + " Hz" : "" }   // offscreen (tests): no rate
    function step(dt) { if (!paused) dist = (dist + dt * speed) % (2 * travel) }

    Component.onCompleted: Theme.accent = "aurora"
    property FrameAnimation clock: FrameAnimation { running: true; onTriggered: app.step(frameTime) }
    property Connections input: Connections {
        target: pad
        function onPressed(b) {
            if (b === "up") app.speedIdx = Math.min(app.speeds.length - 1, app.speedIdx + 1)
            else if (b === "down") app.speedIdx = Math.max(0, app.speedIdx - 1)
            else if (b === "a") app.paused = !app.paused
        }
    }

    // One screen's slice of the track: a dark field, fixed markers to judge the blur against, the ball where it is.
    component Field: Item {
        id: field
        property real ballY: -1000
        anchors.fill: parent
        Item {
            width: parent.height > 0 ? Math.round(1080 * parent.width / parent.height) : 1920
            height: 1080; anchors.centerIn: parent; scale: parent.height / 1080
            Repeater {   // a still ruler every 120 rows, beside the ball's path
                model: 9
                Rectangle { x: parent.width / 2 - 200; y: 120 * (index + 1) - 2; width: 60; height: 4; color: "#5a6080" }
            }
            Repeater {
                model: 9
                Rectangle { x: parent.width / 2 + 140; y: 120 * (index + 1) - 2; width: 60; height: 4; color: "#5a6080" }
            }
            Rectangle {
                objectName: "ball"
                x: (parent.width - app.ball) / 2; y: field.ballY
                width: app.ball; height: app.ball; radius: app.ball / 2; color: "#ff2020"
                visible: y > -app.ball && y < 1080
            }
        }
        TapHandler { onTapped: app.paused = !app.paused }
    }

    property Window top: Window {
        title: "Motion Clarity Test"
        width: 1920; height: 1080; color: "#0b0c14"; visible: !shotMode
        Field { ballY: app.topY }
        Text {
            x: 40; y: 30; color: "#c8cce0"; font.family: Theme.font; font.pixelSize: 34; font.weight: Font.Black
            text: ["Motion Clarity Test", app.speed + " px/s", app.paused ? "paused" : "", app.hz(Screen.refreshRate)]
                  .filter(x => x).join("  ·  ")
        }
        Text {
            x: 40; y: parent.height - 70; color: "#8088a8"; font.family: Theme.font; font.pixelSize: 28; font.weight: Font.Black
            text: "Up / Down  speed     A  pause     Home  quit"
        }
    }
    property Window bottom: Window {
        title: "Motion Clarity Test (Bottom)"
        width: 1240; height: 1080; color: "#0b0c14"; visible: !shotMode
        Field { ballY: app.bottomY }
        Text {
            x: 40; y: 30; color: "#c8cce0"; font.family: Theme.font; font.pixelSize: 34; font.weight: Font.Black
            text: [app.speed + " px/s", app.hz(Screen.refreshRate)].filter(x => x).join("  ·  ")
        }
    }
}
