import QtQuick

// In-game menu on the bottom screen (Home tapped while a game runs; backend.gameMenu). The game is paused while it
// is open: Azahar, Eden and RetroArch by their own pause, everything else (Steam too) frozen by Backend, which continues
// it as the menu closes (gameMenu = false), before any key or chord below reaches it. Azahar and Eden get their hotkeys
// (quick save/load, screens, docked mode...), RetroArch its network commands and its own menu (on the top screen, in
// its window), Steam its overlay and Quick Access; others get Resume and Quit.
Item {
    id: menu
    property bool open: backend.gameMenu
    property int sel: 0
    property var game: []                    // running emulator process names, read when the menu opens
    property var settings: null              // the Settings panel: its option rows are the Performance page's
    property var launched: ({})              // the running game (backend.launchedGame), read when the menu opens
    property bool screenChanged: false       // a screen row changed: applied the same way
    property bool perfChanged: false         // a Performance row changed: apply it on leaving the page or the menu
    property bool peanutsChanged: false      // a Peanuts Native row changed: handed to the running game the same way
    property bool bananaChanged: false       // a Banana Native row changed: the same, through banana.sh
    property bool hookshotChanged: false     // a Hookshot row changed: the same, through hookshot.sh
    property bool longshotChanged: false     // a Longshot row changed: the same, through longshot.sh
    readonly property bool azahar: game.indexOf("azahar") >= 0 || game.indexOf("azahar-rf") >= 0   // Azahar RF: Azahar's hotkeys
    readonly property bool lichii: game.indexOf("lichii") >= 0   // an Eden fork: Eden's hotkeys, so Eden's items
    readonly property bool eden: game.indexOf("eden") >= 0 || lichii
    readonly property bool edenDuo: game.indexOf("eden-duo-cli") >= 0   // pause (F4) only: eden-cli has none of Eden's other keys
    readonly property bool retroarch: game.indexOf("retroarch") >= 0
    readonly property bool steam: game.indexOf("steam") >= 0
    readonly property bool wwhd: game.indexOf("wwhd") >= 0
    readonly property bool gbaDs: game.indexOf("gba-ds") >= 0
    readonly property bool pocketNative: game.indexOf("pocket-native") >= 0   // a 3DS game recompiled (a user port, COMP-4)
    readonly property bool peanuts: game.indexOf("peanuts-linux") >= 0       // a Switch game recompiled (Peanuts Native, a user port)
    readonly property bool banana: game.indexOf("banana-linux") >= 0         // a Switch 2 game run natively (Banana Native, a user port)
    readonly property bool hookshot: game.indexOf("hookshot") >= 0           // Ocarina of Time for the Switch 2 recompiled (Hookshot, a user port)
    readonly property bool longshot: game.indexOf("longshot-game") >= 0      // the same through Longshot, Hookshot's continuation (a user port)
    readonly property bool armsx2: game.indexOf("armsx2-qt") >= 0            // PS2: the hotkeys start_armsx2.sh binds, and its settings

    property real openedAt: 0
    onOpenChanged: {
        if (open) {
            game = backend.runningGame(); launched = backend.launchedGame(); group = null; parents = []; sel = 0; openedAt = Date.now()
            if (hasPerf()) settings.features(perfEmu(), perfCore())   // loaded here: not from the page's binding
            if (settings) settings.eqRefresh()                        // the Sound page: what plays now, and its EQ
        } else {
            applyPerf()
            if (networkOpen) network.item.close()   // the game resumed or ended under it: stop a Bluetooth scan
        }
    }

    // Performance: the game's CPU and GPU caps and its screens, saved to its own keys as in its Settings page, so the next launch
    // loads them. Games only: a tool has no keys to save to.
    function hasPerf() { return game.length > 0 && !!launched.path }
    function perfFile() { return launched.path.split("/").pop() }
    function perfPrefix() { return launched.sys + '["' + perfFile() + '"]' }
    function perfEmu() {   // an app's own (X-Asgard-Emulator) is fixed; else the game's choice, the system's, the default
        return launched.fixedEmulator ? launched.emulator
                                      : settings.get(perfPrefix() + ".emulator", settings.get(launched.sys + ".emulator", launched.emulator))
    }
    function perfCore() { return settings.get(perfPrefix() + ".core", settings.get(launched.sys + ".core", launched.core)) }
    function perfPage() {
        settings.rev                         // re-evaluate after changes
        const rows = settings.perfRows(perfPrefix(), perfEmu(), perfCore(), launched.sys)
        if (!rows) return [{ icon: "refresh", title: "Loading…", sub: "", run: () => {} }]
        return rows.map(r => {
            const step = d => { r.step(d); perfChanged = true }
            return { icon: "chip", title: r.title, sub: "‹  " + r.value + "  ›", step: step, run: () => step(1) }
        })
    }
    function screenPage(keys) {
        settings.rev
        const rows = settings.screenRows(perfPrefix(), perfEmu(), perfCore(), launched.sys, keys)
        if (!rows) return [{ icon: "refresh", title: "Loading…", sub: "", run: () => {} }]
        return rows.map(r => {
            const step = d => { r.step(d); screenChanged = true }
            return { icon: "display", title: r.title, sub: "‹  " + r.value + "  ›", step: step, run: () => step(1) }
        })
    }
    // Five rows to a page, Back among them, so a screen's colour is a page of its own.
    function colourTile(screen) {
        return { icon: "display", title: "Colour", sub: "Warmth, tint and contrast",
                 page: () => screenPage([screen + "_warmth", screen + "_tint", screen + "_contrast"]) }
    }
    // Peanuts Native's page: the game's own per-game rows (es_features.cfg "peanuts") that its host takes while the game runs. Saved to
    // the game's keys like any row; on the way out its launcher (PEANUTS_LIVE in the game's environment) writes them into the game's
    // control file (peanuts.sh --live).
    readonly property var peanutsKeys: ["peanuts_fps_target", "peanuts_opmode", "peanuts_vk_stretch", "peanuts_vk_fsr"]
    function peanutsPage() {
        settings.rev
        const rows = settings.screenRows(perfPrefix(), perfEmu(), perfCore(), launched.sys, peanutsKeys)
        if (!rows) return [{ icon: "refresh", title: "Loading…", sub: "", run: () => {} }]
        return rows.map(r => {
            const step = d => { r.step(d); peanutsChanged = true }
            return { icon: "gear", title: r.title, sub: "‹  " + r.value + "  ›", step: step, run: () => step(1) }
        })
    }
    // Banana Native's page, as Peanuts Native's: the rows its host takes while the game runs (its control file has no console mode:
    // that one stays on the game's Settings page, as the other start-time ones). banana.sh --live writes them on the way out.
    readonly property var bananaKeys: ["banana_fps_target", "banana_vk_fsr", "banana_lsfg", "banana_lsfg_mult"]
    function bananaPage() {
        settings.rev
        const rows = settings.screenRows(perfPrefix(), perfEmu(), perfCore(), launched.sys, bananaKeys)
        if (!rows) return [{ icon: "refresh", title: "Loading…", sub: "", run: () => {} }]
        return rows.map(r => {
            const step = d => { r.step(d); bananaChanged = true }
            return { icon: "gear", title: r.title, sub: "‹  " + r.value + "  ›", step: step, run: () => step(1) }
        })
    }
    // Hookshot's page, as Banana Native's: the rows its own menu (F1) applies at once (the Profile needs a restart: that one stays
    // on the game's Settings page). hookshot.sh --live sets them in the running game through its control socket on the way out.
    readonly property var hookshotKeys: ["hookshot_frame_rate_cap", "hookshot_resolution", "hookshot_base_quality",
                                         "hookshot_grass_density", "hookshot_foliage_distance", "hookshot_shadow_distance",
                                         "hookshot_dlss", "hookshot_frame_generation", "hookshot_fps_counter"]
    function hookshotPage() {
        settings.rev
        const rows = settings.screenRows(perfPrefix(), perfEmu(), perfCore(), launched.sys, hookshotKeys)
        if (!rows) return [{ icon: "refresh", title: "Loading…", sub: "", run: () => {} }]
        return rows.map(r => {
            const step = d => { r.step(d); hookshotChanged = true }
            return { icon: "gear", title: r.title, sub: "‹  " + r.value + "  ›", step: step, run: () => step(1) }
        })
    }
    // Longshot's page, as Hookshot's: every row of the game's Longshot options but the Profile (Longshot applies that one at the
    // next start: it stays on the game's Settings page). longshot.sh --live sets them in the running game through its control socket.
    readonly property var longshotKeys: ["longshot_frame_rate_cap", "longshot_dlss", "longshot_resolution", "longshot_sharpness",
                                         "longshot_game_aa", "longshot_anisotropic_filtering", "longshot_view_distance_preset",
                                         "longshot_lod_distance", "longshot_foliage_distance", "longshot_ground_detail_distance",
                                         "longshot_grass_distance", "longshot_shadow_distance", "longshot_shadow_resolution",
                                         "longshot_bloom_resolution", "longshot_fog_resolution_limit", "longshot_fog_preset",
                                         "longshot_fog_volumetric_off", "longshot_fluid_simulation_off", "longshot_ground_mist_off",
                                         "longshot_fps_counter"]
    function longshotPage() {
        settings.rev
        const rows = settings.screenRows(perfPrefix(), perfEmu(), perfCore(), launched.sys, longshotKeys)
        if (!rows) return [{ icon: "refresh", title: "Loading…", sub: "", run: () => {} }]
        return rows.map(r => {
            const step = d => { r.step(d); longshotChanged = true }
            return { icon: "gear", title: r.title, sub: "‹  " + r.value + "  ›", step: step, run: () => step(1) }
        })
    }
    // ARMSX2's settings (OVR-6): the game's rows of its Emulator options' ARMSX2 submenu, laid out the same way (each feature's
    // group under "ARMSX2/"): a section with sections in it is a sub-grid, one with only rows a page. Saved to the game's keys like
    // any row; start_armsx2.sh writes them into ARMSX2's settings at its next start, so nothing is handed to the running game.
    function armsx2Page(keys) {
        settings.rev
        const rows = settings.screenRows(perfPrefix(), perfEmu(), perfCore(), launched.sys, keys)
        if (!rows) return [{ icon: "refresh", title: "Loading…", sub: "", run: () => {} }]
        return rows.map(r => ({ icon: "gear", title: r.title, sub: "‹  " + r.value + "  ›", step: r.step, run: () => r.step(1) }))
    }
    function armsx2Section(path) {           // the tile of the section `path` ("ARMSX2/Graphics/Display")
        const feats = settings.features(perfEmu(), perfCore()) || []
        const depth = path.split("/").length
        const rows = [], subs = []
        for (const f of feats) {
            if (f.group === path) rows.push(f.key)
            else if (f.group && f.group.startsWith(path + "/") && subs.indexOf(f.group.split("/")[depth]) < 0)
                subs.push(f.group.split("/")[depth])
        }
        const title = path.split("/").pop()
        const note = "Saved for this game · ARMSX2 takes it at its next start"
        const page = { icon: "gear", title: subs.length ? "General" : title, sub: rows.length + " settings",
                       page: () => armsx2Page(rows), note: note }
        if (!subs.length) return page
        return { icon: "list", title: title, sub: subs.join(", "), get items() {
            settings.rev
            return (rows.length ? [page] : []).concat(subs.map(n => armsx2Section(path + "/" + n)))
        } }
    }
    function armsx2Tile() {
        return { icon: "gear", title: "ARMSX2 settings", sub: "Every setting, for this game", get items() {
            settings.rev
            const feats = settings.features(perfEmu(), perfCore())
            if (!feats) return [{ icon: "refresh", title: "Loading…", sub: "", run: () => {} }]
            const tops = []
            for (const f of feats)
                if (f.group && f.group.startsWith("ARMSX2/") && tops.indexOf(f.group.split("/")[1]) < 0) tops.push(f.group.split("/")[1])
            return tops.map(n => armsx2Section("ARMSX2/" + n))
        } }
    }
    function topScreenPage() { return screenPage(["top_refresh", "top_brightness", "top_ultra_black"]).concat([colourTile("top")]) }
    function bottomScreenPage() { return screenPage(["bottom_refresh", "bottom_brightness"]).concat([colourTile("bottom")]) }
    function perfTiles() {
        return [{ icon: "chip", title: "CPU and GPU", sub: "Clocks and cores", page: perfPage,
                  note: "Applies when you leave · A core type turned back on needs a game restart" },
                { icon: "display", title: "Top screen", sub: "Refresh, brightness, colour", page: topScreenPage, note: "Applies when you leave" },
                { icon: "display", title: "Bottom screen", sub: "Refresh, brightness, colour", page: bottomScreenPage, note: "Applies when you leave" }]
    }
    // Applied once, on the way out: the game is paused meanwhile, and each apply stops autotune and cycles the cores.
    // Guarded by the profile's marker: a game that ended with the menu open has had its restore already.
    function applyPerf() {
        const args = settings.q(launched.sys) + " " + settings.q(perfFile())
        if (perfChanged) {
            perfChanged = false
            backend.shell("[ -f /run/asgard-perf.saved ] && /usr/share/asgard/asgard-perf-profile.sh cpu " + args)
        }
        if (screenChanged) {
            screenChanged = false
            backend.shell("[ -f /run/asgard-perf.saved ] && /usr/share/asgard/asgard-perf-profile.sh screens " + args)
        }
        if (peanutsChanged) {
            peanutsChanged = false
            backend.shell("p=$(pidof -s peanuts-linux) && L=$(tr '\\0' '\\n' </proc/$p/environ | sed -n 's/^PEANUTS_LIVE=//p') && "
                          + "[ -x \"$L\" ] && \"$L\" --live $p")
        }
        if (bananaChanged) {
            bananaChanged = false
            backend.shell("p=$(pidof -s banana-linux) && L=$(tr '\\0' '\\n' </proc/$p/environ | sed -n 's/^BANANA_LIVE=//p') && "
                          + "[ -x \"$L\" ] && \"$L\" --live $p")
        }
        if (hookshotChanged) {
            hookshotChanged = false
            backend.shell("p=$(pidof -s hookshot) && L=$(tr '\\0' '\\n' </proc/$p/environ | sed -n 's/^HOOKSHOT_LIVE=//p') && "
                          + "[ -x \"$L\" ] && \"$L\" --live $p")
        }
        if (longshotChanged) {
            longshotChanged = false
            backend.shell("p=$(pidof -s longshot-game) && L=$(tr '\\0' '\\n' </proc/$p/environ | sed -n 's/^LONGSHOT_LIVE=//p') && "
                          + "[ -x \"$L\" ] && \"$L\" --live $p")
        }
    }

    // Wi-Fi and Bluetooth (MENU-6): Settings' own pages, on the menu's screen. The menu is in whichever window is on the
    // physical bottom screen and Settings in the other, so it has its own Settings, made the first time it's used.
    // Its tiles are a getter: read each time the sub-grid is shown, and again when the page closes (networkOpen is a
    // dependency of `shown`), so On / Off follows what was switched there rather than the menu's opening.
    function networkTile() {
        return { icon: "wifi", title: "Wi-Fi and Bluetooth", sub: "Networks, headphones, controllers", get items() {
            networkOpen
            return [
                { icon: "wifi", title: "Wi-Fi", sub: backend.getSetting("wifi.enabled", "1") === "1" ? "On" : "Off",
                  run: () => openNetwork("Wi-Fi") },
                { icon: "bluetooth", title: "Bluetooth", sub: backend.getSetting("bluetooth.enabled", "") === "1" ? "On" : "Off",
                  run: () => openNetwork("Bluetooth") }] } }
    }
    // Sound (SND-7): the EQ of the output that plays (the speaker, or the headphones in the jack) and its bass, mid and
    // treble, Settings' own rows, heard at once: set on the running EQ with no gap in the game's sound. Four rows and
    // Back fill the page. Bluetooth has no EQ, so it shows the speaker's and Back says so.
    function soundOut() {
        const e = settings.live.eq
        return e && e.output === "headphones" ? "headphones" : "speaker"
    }
    function soundPage() {
        settings.rev                         // re-evaluate after changes
        if (!settings.live.eq) return [{ icon: "refresh", title: "Loading…", sub: "", run: () => {} }]
        return settings.soundRows(soundOut()).map(r => ({ icon: "speaker", title: r.title, sub: "‹  " + r.value + "  ›",
                                                          step: r.step, run: () => r.step(1) }))
    }
    readonly property var soundTile: ({ icon: "speaker", title: "Sound", sub: "EQ, bass, mid and treble", page: () => soundPage(),
        get note() {
            settings.rev
            const e = settings.live.eq
            return e && e.output === "bluetooth" ? "Bluetooth has no EQ; these are the speaker's" : "Sound"
        } })
    function openNetwork(title) { network.active = true; network.item.showNetwork(title) }
    readonly property bool networkOpen: network.status === Loader.Ready && network.item.open

    function resume(keys) {                  // close, run the hotkeys, unpause
        backend.gameMenu = false
        for (const k of keys || []) backend.gameKeys(k)
        if (azahar || eden || edenDuo) backend.gameKeys("F4")
        if (retroarch) backend.retroarch("PAUSE_TOGGLE")
    }
    function raResume(cmd) {                 // a RetroArch command (it runs while paused), then unpause
        backend.retroarch(cmd)
        resume()
    }
    // The rarer and riskier actions sit in sub-grids (a tile with `items`), so a menu stays within the 5 rows the
    // bottom screen fits. Exit groups Back to Home, Restart, Quit and save log and Quit: Back to Home and the log
    // only for games (tools have no kill data to freeze); Back to Home resumes first so the menu's own pause
    // (RetroArch, Azahar, Eden) is undone. "Quit and save log" is for a hung game: keeps its log and a core dump.
    function withExit(list, restart, quit) {
        if (hasPerf())
            list = list.concat([{ icon: "gauge", title: "Performance", sub: "CPU, GPU and screens for this game", items: perfTiles() }])
        list = list.concat(settings ? [soundTile] : []).concat([networkTile()])
        const exit = (game.length ? [{ icon: "home", title: "Back to Home", sub: "The game waits in the background",
                                       run: () => { resume(); backend.toBackground() } }] : [])
            .concat(restart ? [restart] : [])
            .concat(game.length ? [{ icon: "save", title: "Quit and save log",
                                     sub: "For a hang: keeps its log and a core dump",
                                     run: () => backend.quitGame(true) }] : [])
            .concat([quit])
        return list.concat(exit.length > 1 ? [{ icon: "power", title: "Exit", items: exit,
                                                sub: restart ? "Home, restart or quit" : "Home or quit" }] : exit)
    }
    readonly property var quitGame: ({ icon: "power", title: "Quit game", sub: "Back to Asgard Home",
                                       run: () => backend.quitGame() })
    readonly property var restartKey: ({ icon: "refresh", title: "Restart", sub: "Unsaved progress is lost",
                                         run: () => { backend.gameMenu = false; backend.gameKeys("F6") } })
    readonly property var items: azahar ? withExit([
        { icon: "gamepad", title: "Resume", sub: "Back to the game", run: () => resume() },
        { icon: "save", title: "Quick save", sub: "Save state to the quick slot", run: () => resume(["Alt+S"]) },
        { icon: "load", title: "Quick load", sub: "Load the quick slot", run: () => resume(["Alt+L"]) },
        { icon: "display", title: "Screen", sub: "Swap, layout, HD textures", items: [
            { icon: "display", title: "Swap screens", sub: "Top and bottom trade places", run: () => resume(["F9"]) },
            { icon: "list", title: "Change layout", sub: "Next screen layout", run: () => resume(["F10"]) },
            { icon: "palette", title: "Custom textures", sub: "HD texture pack on / off", run: () => resume(["F7"]) }
        ] },
        { icon: "sparkle", title: "Screenshot", sub: "Saved by Azahar", run: () => resume(["Ctrl+P"]) }
    ], restartKey, quitGame) : steam ? withExit([
        { icon: "gamepad", title: "Resume", sub: "Back to the game", run: () => resume() },
        { icon: "list", title: "Steam overlay", sub: "Opens on the top screen",
          run: () => { backend.gameMenu = false; backend.padChord(["Gamepad:Button:Guide"]) } },
        { icon: "gear", title: "Quick Access", sub: "Steam's side menu",
          run: () => { backend.gameMenu = false; backend.padChord(["Gamepad:Button:QuickAccess"]) } }
    ], null, { icon: "power", title: "Exit Steam", sub: "Closes Steam and its game", run: () => backend.quitGame() })
    : retroarch ? withExit([
        { icon: "gamepad", title: "Resume", sub: "Back to the game", run: () => resume() },
        // Unpause first: RetroArch keeps a paused game paused after its menu closes.
        { icon: "list", title: "RetroArch menu", sub: "Opens on the top screen",
          run: () => { backend.gameMenu = false; backend.retroarch("PAUSE_TOGGLE"); backend.retroarch("MENU_TOGGLE") } },
        { icon: "save", title: "Quick save", sub: "Save state to the current slot", run: () => raResume("SAVE_STATE") },
        { icon: "load", title: "Quick load", sub: "Load the current slot", run: () => raResume("LOAD_STATE") },
        { icon: "sparkle", title: "Screenshot", sub: "Saved by RetroArch", run: () => raResume("SCREENSHOT") }
    ], { icon: "refresh", title: "Restart", sub: "Unsaved progress is lost", run: () => raResume("RESET") }, quitGame)
    : eden ? withExit([
        // No save states on Switch emulators: games save themselves.
        { icon: "gamepad", title: "Resume", sub: "Back to the game", run: () => resume() },
        { icon: "display", title: "Docked mode", sub: "Docked (sharper) / handheld (faster)", run: () => resume(["F10"]) },
        { icon: "gauge", title: "Speed limit", sub: "Unlock / restore the frame limit", run: () => resume(["Ctrl+U"]) },
        { icon: "chip", title: "Performance overlay", sub: "FPS and frame times", run: () => resume(["Ctrl+V"]) },
        { icon: "sparkle", title: "Screenshot", sub: lichii ? "Saved by Lichii" : "Saved by Eden", run: () => resume(["Ctrl+P"]) }
    ], restartKey, quitGame) : wwhd ? withExit([
        // Wind Waker HD's settings overlay (F1 in its TV window: graphics, display, GamePad screen, save states).
        { icon: "gamepad", title: "Resume", sub: "Back to the game", run: () => resume() },
        { icon: "gear", title: "Wind Waker HD settings", sub: "Opens on the top screen", run: () => resume(["F1"]) }
    ], null, quitGame) : gbaDs ? withExit([
        // GBA DS: F1 is its Home (patch 0001: the pad's Home alone is this menu); F1 with S or A is Home+R / Home+L,
        // its quick state hotkeys.
        { icon: "gamepad", title: "Resume", sub: "Back to the game", run: () => resume() },
        { icon: "list", title: "GBA DS menu", sub: "Opens on the bottom screen", run: () => resume(["F1"]) },
        { icon: "save", title: "Quick save", sub: "Save state to the quick slot", run: () => resume(["F1+S"]) },
        { icon: "load", title: "Quick load", sub: "Load the quick slot", run: () => resume(["F1+A"]) }
    ], null, quitGame) : pocketNative ? withExit([
        // Pocket Native's own menu (layouts, frame cap, controls, per-game options): SIGUSR1 opens it, as the pad's
        // Home no longer does under Asgard (ZAKURO_MENU_BUTTONS=0 in its launcher, MENU-1).
        { icon: "gamepad", title: "Resume", sub: "Back to the game", run: () => resume() },
        { icon: "list", title: "Pocket Native menu", sub: "Opens on the top screen",
          run: () => { resume(); backend.shell("kill -USR1 $(pidof pocket-native)") } }
    ], null, quitGame) : peanuts ? withExit([
        { icon: "gamepad", title: "Resume", sub: "Back to the game", run: () => resume() },
        { icon: "gear", title: "Peanuts Native", sub: "Frame rate, console mode, display", page: peanutsPage,
          note: "Applies when you leave · Saved for this game" }
    ], null, quitGame) : banana ? withExit([
        { icon: "gamepad", title: "Resume", sub: "Back to the game", run: () => resume() },
        { icon: "gear", title: "Banana Native", sub: "Frame rate, FSR, frame generation", page: bananaPage,
          note: "Applies when you leave · Saved for this game" }
    ], null, quitGame) : hookshot ? withExit([
        // Hookshot's own menu: F1 opens it (its Menu shortcut row: F1 in every choice), as the pad's Home does in the game.
        { icon: "gamepad", title: "Resume", sub: "Back to the game", run: () => resume() },
        { icon: "list", title: "Hookshot menu", sub: "Opens on the top screen", run: () => resume(["F1"]) },
        { icon: "gear", title: "Hookshot", sub: "Frame rate, resolution, detail", page: hookshotPage,
          note: "Applies when you leave · Saved for this game" }
    ], null, quitGame) : longshot ? withExit([
        // Longshot's own menu: F1 opens it (F1 always does); the pad's Home is this menu (longshot.sh sets its Controller
        // menu button to None at every start).
        { icon: "gamepad", title: "Resume", sub: "Back to the game", run: () => resume() },
        { icon: "list", title: "Longshot menu", sub: "Opens on the top screen", run: () => resume(["F1"]) },
        { icon: "gear", title: "Longshot", sub: "Frame rate, resolution, detail, effects", page: longshotPage,
          note: "Applies when you leave · Saved for this game" }
    ], null, quitGame) : armsx2 ? withExit([
        // ARMSX2: keyboard keys start_armsx2.sh binds to its hotkeys (armsx2_settings.py HOTKEYS): F1 save, F7 load, F9 screenshot,
        // F6 reset (Restart), Esc its own menu. The pad's Home is this menu (thor_ayn_button.py).
        { icon: "gamepad", title: "Resume", sub: "Back to the game", run: () => resume() },
        { icon: "save", title: "Quick save", sub: "Save state to the current slot", run: () => resume(["F1"]) },
        { icon: "load", title: "Quick load", sub: "Load the current slot", run: () => resume(["F7"]) },
        { icon: "list", title: "ARMSX2 menu", sub: "Opens on the top screen", run: () => resume(["Esc"]) },
        armsx2Tile(),
        { icon: "sparkle", title: "Screenshot", sub: "Saved by ARMSX2", run: () => resume(["F9"]) }
    ], restartKey, quitGame) : withExit([
        { icon: "gamepad", title: "Resume", sub: "Back to the game", run: () => resume() }
    ], null, quitGame)

    property var group: null                 // the open sub-grid's tile, or null for the top level
    property int groupSel: 0                 // its index, to come back to it
    property var parents: []                 // the groups above it, each with its index
    readonly property bool onPage: !!group && !!group.page   // one column: left / right step the values
    readonly property var shown: group ? [{ icon: "list", title: "Back", sub: group.note || group.title, run: () => back() }]
                                         .concat(group.page ? group.page() : group.items) : items
    function activate(i) {
        const it = shown[i]
        if (it.items || it.page) { parents = parents.concat([{ group: group, sel: groupSel }]); group = it; groupSel = i; sel = 1 } else it.run()
    }
    function back() {
        const up = parents[parents.length - 1]
        sel = groupSel; group = up.group; groupSel = up.sel; parents = parents.slice(0, -1)
        applyPerf()
    }

    function nav(b) {
        if (!open) return false
        // A short tap of Home comes with an extra event (a long press doesn't) that reached the menu as it opened
        // and resumed the game at once: input in the first 400 ms is ignored.
        if (Date.now() - openedAt < 400) return true
        if (networkOpen) { network.item.nav(b); return true }   // B there closes it, back to this menu
        if (onPage && (b === "up" || b === "down" || b === "left" || b === "right")) {
            if (b === "up" && sel > 0) sel--
            else if (b === "down" && sel + 1 < shown.length) sel++
            else if ((b === "left" || b === "right") && shown[sel].step) shown[sel].step(b === "left" ? -1 : 1)
            return true
        }
        if (b === "up" && sel >= 2) sel -= 2
        else if (b === "down" && sel + 2 < shown.length) sel += 2
        else if (b === "left" && sel % 2) sel--
        else if (b === "right" && sel % 2 === 0 && sel + 1 < shown.length) sel++
        else if (b === "a") activate(sel)
        else if (b === "b" && group) back()
        else if (b === "b" || b === "start") resume()
        return true
    }

    visible: open
    Rectangle { anchors.fill: parent; color: "#0b0c14" }
    Rectangle {
        x: 36; y: 36; width: parent.width - 72; height: parent.height - 72; radius: 44
        color: "#ebedf2"; border.color: "white"; border.width: 2

        Text {
            id: pausedTitle
            x: 44; y: 34; text: "Paused"
            font.family: Theme.font; font.pixelSize: 44; font.weight: Font.Black; color: "#2a2b3d"
        }
        Text {                               // the game's rate over the last few seconds before the pause
            visible: backend.pauseFps >= 0
            anchors.left: pausedTitle.right; anchors.leftMargin: 24; anchors.baseline: pausedTitle.baseline
            text: backend.pauseFps + " FPS"; font.family: Theme.font; font.pixelSize: 28; font.weight: Font.Bold
            color: "#6f7186"
        }
        Text {
            anchors.right: parent.right; anchors.rightMargin: 44; y: 46
            text: group ? "B  back" : "B  resume"; font.family: Theme.font; font.pixelSize: 28; font.weight: Font.Bold; color: "#6f7186"
        }
        // two columns of big touch targets. Every menu fits 5 rows (MENU-4); one that did not (a page of 6) ran off the sheet
        // with its last rows out of reach, so the tiles scroll, following the selection
        Flickable {
            id: tiles
            x: 32; y: 120; width: parent.width - 64; height: parent.height - 120 - 28
            clip: true; contentWidth: width; contentHeight: grid.height
            boundsBehavior: Flickable.StopAtBounds
            function follow() {
                const it = rep.itemAt(menu.sel)
                if (!it) return
                if (it.y < contentY) contentY = it.y
                else if (it.y + it.height > contentY + height) contentY = it.y + it.height - height
            }
            Connections { target: menu; function onSelChanged() { tiles.follow() } function onGroupChanged() { tiles.contentY = 0; Qt.callLater(tiles.follow) } }
            Grid {
                id: grid
                columns: menu.onPage ? 1 : 2; columnSpacing: 20; rowSpacing: 18
                Repeater {
                    id: rep
                    model: menu.shown
                    Rectangle {
                        readonly property bool on: index === menu.sel
                        width: menu.onPage ? menu.width - 72 - 64 : (menu.width - 72 - 64 - 20) / 2; height: 150; radius: 30
                        color: on ? "#e6ecff" : "#fbfbfd"
                        border.color: on ? Theme.selA : "transparent"; border.width: 3
                        Image {
                            x: 30; anchors.verticalCenter: parent.verticalCenter; width: 52; height: 52
                            source: "icons/settings/" + modelData.icon + ".svg"; sourceSize: Qt.size(104, 104)
                        }
                        Column {
                            x: 104; anchors.verticalCenter: parent.verticalCenter; width: parent.width - x - 24
                            Text {
                                width: parent.width; elide: Text.ElideRight; text: modelData.title
                                font.family: Theme.font; font.pixelSize: 34; font.weight: Font.Black
                                color: modelData.icon === "power" ? "#c2334d" : "#2a2b3d"
                            }
                            Text {
                                width: parent.width; elide: Text.ElideRight; text: modelData.sub
                                font.family: Theme.font; font.pixelSize: 22; font.weight: Font.Bold; color: "#6f7186"
                            }
                        }
                        MouseArea {
                            anchors.fill: parent
                            onClicked: { backend.sound("select"); menu.sel = index; menu.activate(index) }
                        }
                    }
                }
            }
        }
    }
    Loader { id: network; anchors.fill: parent; active: false; z: 10; sourceComponent: Settings { menuStyle: true } }
}
