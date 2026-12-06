using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using UnityEngine.TextCore;
using UnityEngine.TextCore.Text;
using UnityEngine.UIElements;

namespace OBT.EditorTools
{
    /// Builds Assets/Scenes/Game.unity completely from Blender models, custom OBT shaders, palette.json,
    /// lighting, reflection probes, ACES Bloom/Tonemapping, and UI Toolkit button sprite assets!
    public static class SceneBuilder
    {
        static Dictionary<string, Material> propMats;
        static Dictionary<string, Material> vmMats;

        [MenuItem("One Billion Tokens/2. Build Game Scene")]
        public static void BuildGame()
        {
            ProjectSetup.Run();
            EconomySim.Design();
            BuildPaletteMaterials();

            var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            RenderSettings.ambientMode = AmbientMode.Trilight;
            RenderSettings.ambientSkyColor = new Color(0.28f, 0.24f, 0.18f);
            RenderSettings.ambientEquatorColor = new Color(0.14f, 0.13f, 0.14f);
            RenderSettings.ambientGroundColor = new Color(0.06f, 0.05f, 0.05f);
            RenderSettings.fog = false;

            // 1. Core Manager Systems
            var sys = new GameObject("Systems");
            var look = sys.AddComponent<LookGlobals>();
            look.grunge = AssetDatabase.LoadAssetAtPath<Texture2D>("Assets/Art/Textures/Grunge.png");
            look.Apply();
            sys.AddComponent<Game>();
            sys.AddComponent<Sfx>();
            sys.AddComponent<AutoQuality>();
            var vfx = sys.AddComponent<Vfx>();
            vfx.beamMat = EnsureMat("Assets/Art/Materials/Beam.mat", "OBT/Beam");
            vfx.particleMat = EnsureMat("Assets/Art/Materials/Particle.mat", "OBT/Particle");

            // 2. 1,000,000,000 Token Pile + GPU Procedural Instanced Renderer
            var pileGo = new GameObject("TokenPile");
            pileGo.AddComponent<Pile>();
            var pr = pileGo.AddComponent<PileRenderer>();
            pr.lod0 = FindMesh("Assets/Art/Models/Token.fbx", "Token_LOD0");
            pr.lod1 = FindMesh("Assets/Art/Models/Token.fbx", "Token_LOD1");
            pr.lod2 = FindMesh("Assets/Art/Models/Token.fbx", "Token_LOD2");
            pr.lod3 = FindMesh("Assets/Art/Models/Token.fbx", "Token_LOD3");
            pr.tokenMat = EnsureMat("Assets/Art/Materials/Token.mat", "OBT/Token", m => m.SetFloat("_EnvBoost", 1f));
            pr.underMat = EnsureMat("Assets/Art/Materials/PileUnder.mat", "OBT/PileUnder", m =>
            {
                m.SetTexture("_BedTex", AssetDatabase.LoadAssetAtPath<Texture2D>("Assets/Art/Textures/PackedTokens.png"));
            });

            var fly = sys.AddComponent<FlyTokens>();
            fly.tokenMesh = pr.lod0;
            // Its own asset with GPU instancing enabled: the build strips instancing variants no material uses,
            // which would leave every flying token invisible in players.
            fly.tokenMat = EnsureMat("Assets/Art/Materials/TokenFly.mat", "OBT/Token", m =>
            {
                m.enableInstancing = true;
                m.EnableKeyword("_SOLO_ON");
                m.SetFloat("_EnvBoost", 1f);
                m.SetVector("_SoloStyle", Vector4.zero);
            });

            // 3. World, Vault Architecture, Lighting, Reflection Probes, Post-Processing & Interactive Machines
            var world = sys.AddComponent<World>();
            BuildVaultAndLighting(world);

            // 4. Sweeper Bot Flock
            var flock = new GameObject("SweeperFlock").AddComponent<SweeperFlock>();
            var botSrc = Put("Machines/SweeperBot", flock.transform, new Vector3(0, -100, 0));
            botSrc.SetActive(false);
            flock.botPrefab = botSrc;

            // 5. Player + Camera + 5 Hero Blender Viewmodels + Portable Hopper Hologram
            BuildPlayer(world);

            // 6. UI Toolkit Document + Button Sprite Atlas + TouchPad
            BuildUi(sys);

            Directory.CreateDirectory("Assets/Scenes");
            EditorSceneManager.SaveScene(scene, "Assets/Scenes/Game.unity");
            EditorBuildSettings.scenes = new[] { new EditorBuildSettingsScene("Assets/Scenes/Game.unity", true) };
            AssetDatabase.SaveAssets();
            Debug.Log("OBT SceneBuilder: Assets/Scenes/Game.unity built successfully!");
        }

        static void BuildVaultAndLighting(World world)
        {
            var root = new GameObject("CoinPusherColossus").transform;
            Transform G(string n) { var t = new GameObject(n).transform; t.SetParent(root); return t; }
            var shell = G("Shell");
            var risers = G("Risers");
            var decks = G("Decks");
            var top = G("Top");
            var lobby = G("ServiceDeck");
            var mach = G("Machines");
            var moving = G("Moving");
            var lights = G("Lights");
            float H = VaultLayout.Half;
            int L = VaultLayout.Levels;

            // ---- Key light: warm white from high over the front glass, so every shelf ledge throws a crisp shadow ----
            var sunGo = new GameObject("CabinetKey");
            sunGo.transform.SetParent(lights);
            sunGo.transform.rotation = Quaternion.Euler(54f, -24f, 0f);
            var sun = sunGo.AddComponent<Light>();
            sun.type = LightType.Directional;
            sun.color = new Color(1.0f, 0.92f, 0.80f);
            sun.intensity = 1.7f;
            sun.shadows = LightShadows.Soft;
            sun.shadowStrength = 0.72f;
            sun.shadowBias = 0.05f;
            sun.shadowNormalBias = 0.30f;
            RenderSettings.sun = sun;
            // The giant arcade hall outside tints the fill: violet sky, teal-warm horizon
            RenderSettings.ambientSkyColor = new Color(0.30f, 0.24f, 0.36f);
            RenderSettings.ambientEquatorColor = new Color(0.20f, 0.17f, 0.17f);
            RenderSettings.ambientGroundColor = new Color(0.07f, 0.06f, 0.07f);

            // ---- The giant arcade hall seen through the glass ----
            PutOr("Env/Cab_Backdrop", shell, Vector3.zero, 0f, false, null);

            // ---- Glass walls: east, west and front, 8 m bays from the trough floor to the top ----
            float gy = VaultLayout.LevelY(L - 1);
            for (int i = 0; i < 8; i++)
            {
                float c = -28f + i * 8f;
                PutOr("Env/Cab_GlassBay", shell, new Vector3(H, gy, c), -90f, false, null);
                PutOr("Env/Cab_GlassBay", shell, new Vector3(-H, gy, c), 90f, false, null);
                // The two centre front bays start above the PAYOUT sign so their mullion and transoms don't cross the slot
                // (the extra height hides above the machine top)
                PutOr("Env/Cab_GlassBay", shell, new Vector3(c, Mathf.Abs(c) > 5f ? gy : -19.4f, H), 180f, false, null);
            }
            // ---- Back wall around the Service Deck opening ----
            foreach (float bx in new[] { -28f, -20f, 20f, 28f })
                PutOr("Env/Cab_BackPanel", shell, new Vector3(bx, 0f, -H), 0f, false, new Box(new Vector3(0, 7f, -0.2f), new Vector3(8f, 14f, 0.4f), "Cab_EnamelNavy"));
            for (int i = 0; i < 8; i++)
                PutOr("Env/Cab_BackHeader", shell, new Vector3(-14f + i * 4f, VaultLayout.LobbyCeil, -H), 0f, false, new Box(new Vector3(0, 2.75f, -0.2f), new Vector3(4f, 5.5f, 0.4f), "Cab_EnamelNavy"));
            // ---- Machine top with light bars ----
            for (int x = 0; x < 8; x++)
                for (int z = 0; z < 8; z++)
                    PutOr("Env/Cab_TopPanel", top, new Vector3(-28f + x * 8f, VaultLayout.CeilingY, -28f + z * 8f), 0f, false, new Box(new Vector3(0, 0.15f, 0), new Vector3(8f, 0.3f, 8f), "Cab_EnamelNavy"));

            // ---- Six pusher shelves: decks, risers with pusher bays, pushers, ramps and obstacles ----
            world.pushers = new Transform[L * VaultLayout.PusherModules];
            for (int l = 0; l < L; l++)
            {
                float y = VaultLayout.LevelY(l);
                float z0 = VaultLayout.ShelfZ[l], z1 = VaultLayout.ShelfZ[l + 1];
                for (float z = z0 + 1f; z < z1; z += 2f)
                    for (int x = 0; x < 32; x++)
                        PutOr("Env/Cab_Deck" + l, decks, new Vector3(-31f + x * 2f, y, z), 0f, false, new Box(new Vector3(0, -0.1f, 0), new Vector3(2f, 0.2f, 2f), "Cab_Deck" + l));

                for (int i = 0; i < 8; i++)
                {
                    float rx = -28f + i * 8f;
                    int m = System.Array.IndexOf(VaultLayout.PusherModuleX, rx);
                    bool bay = m >= 0 && VaultLayout.HasPusher(l, m);
                    var riser = PutOr(bay ? "Env/Cab_RiserBay" : "Env/Cab_RiserSolid", risers, new Vector3(rx, y, z0), 0f, false,
                        bay ? new Box(new Vector3(0, 3.1f, -0.3f), new Vector3(8f, 2.8f, 0.6f), "Cab_EnamelNavy")
                            : new Box(new Vector3(0, 2.25f, -0.3f), new Vector3(8f, 4.5f, 0.6f), "Cab_EnamelNavy"));
                    // Each shelf's riser trim takes that shelf's accent colour (S1 teal ... S6 red), like the concept
                    if (riser && l < 5) SwapMat(riser, "Cab_Gold", "Cab_Accent" + l);
                    if (!bay) continue;
                    int k = l * VaultLayout.PusherModules + m;
                    var pu = PutOr("Env/Cab_Pusher", moving, new Vector3(rx, y, VaultLayout.PusherFace[k]), 0f, true,
                        new Box(new Vector3(0, 0.75f, -2f), new Vector3(8f, 1.5f, 4f), "Cab_ChromeSatin"), false);
                    if (pu) world.pushers[k] = pu.transform;
                }

                VaultLayout.StairTransform(l, out Vector3 sp, out float syaw);
                PutOr("Env/Cab_Ramp", decks, sp, syaw, true, new Box(new Vector3(4.5f, -2.35f, 0), new Vector3(10.06f, 0.2f, 2.5f), "Cab_Tread", new Vector3(0, 0, -26.565f)));

                // Gutter chutes on both glass walls
                for (int side = 0; side < 2; side++)
                {
                    VaultLayout.WallChuteTransform(l, side, out Vector3 cp, out float cyaw);
                    var ch = Put("Machines/WallChute", mach, cp, cyaw, false, false, true);
                    if (ch) world.wallChutes.Add(ch.transform);
                }
                // Token elevator pad
                var lift = Put("Machines/CargoLift", mach, VaultLayout.LiftPos(l), VaultLayout.LiftYaw(l), false, false, true);
                if (lift) world.lifts.Add(lift.transform);
                // Conveyor rails near the front ledge (hidden until restored)
                for (int sx = -1; sx <= 1; sx += 2)
                {
                    var conv = Put("Machines/Conveyor", mach, new Vector3(sx * 12f, y, z1 - 2.5f), 90f, false);
                    if (conv) { conv.SetActive(false); world.conveyors.Add(conv); }
                }
            }
            foreach (var pn in VaultLayout.Pins)
                PutOr("Env/Cab_Pin", decks, new Vector3(pn.x, VaultLayout.LevelY((int)pn.z), pn.y), 0f, true, new Box(new Vector3(0, VaultLayout.PinH * 0.5f, 0), new Vector3(0.7f, VaultLayout.PinH, 0.7f), "Cab_Chrome"));
            foreach (var bm in VaultLayout.Bumpers)
                PutOr("Env/Cab_Bumper", decks, new Vector3(bm.x, VaultLayout.LevelY((int)bm.z), bm.y), 0f, true, new Box(new Vector3(0, 1.1f, 0), new Vector3(2.4f, 2.2f, 2.4f), "Cab_EnamelRed"));
            foreach (var spn in VaultLayout.Spinners)
            {
                var so = PutOr("Env/Cab_Spinner", moving, new Vector3(spn.x, VaultLayout.LevelY((int)spn.z), spn.y), 0f, false, null, false);
                if (so) world.spinners.Add(so.transform);
            }

            // ---- Heroes: bonus wheel + billion counter, drop chute, payout slot ----
            PutOr("Env/CabH_BonusWheelFrame", shell, VaultLayout.WheelHub, 180f, false, null);
            var disc = PutOr("Env/CabH_BonusWheelDisc", moving, VaultLayout.WheelHub, 180f, false, null, false);
            world.wheelDisc = disc ? disc.transform : null;
            PutOr("Env/CabH_DropChute", top, VaultLayout.DropChuteTop, 0f, true, null);
            PutOr("Env/CabH_PayoutSlot", shell, VaultLayout.PayoutSlot, 180f, false, null);

            var marqCountGo = new GameObject("BillionCounter");
            marqCountGo.transform.SetParent(shell, false);
            // On the wheel frame's counter-sign face (hub-local (0, 6.6, +0.35), placed with yaw 180), just proud of it.
            // The world-text material is depth tested, so the old spot 0.9 m behind the face hid the counter entirely.
            marqCountGo.transform.position = new Vector3(0, VaultLayout.WheelHub.y + 6.6f, VaultLayout.WheelHub.z - 0.35f - 0.03f);
            var mc = marqCountGo.AddComponent<TextMesh>();
            mc.text = "1,000,000,000";
            mc.fontSize = 86;
            mc.characterSize = 0.165f;
            mc.anchor = TextAnchor.MiddleCenter;
            mc.alignment = TextAlignment.Center;
            mc.color = new Color(1.0f, 0.80f, 0.30f);
            mc.fontStyle = FontStyle.Bold;
            world.marqueeText = mc;

            // ---- Lighting: cool-white top spots over every shelf, warm glow on the wheel and the payout slot ----
            var topWhite = new Color(1.0f, 0.93f, 0.84f);
            foreach (float lz in new[] { -26f, -8f, 10f, 26f })
                foreach (float lxp in new[] { -15f, 15f })
                    Lamp(lights, new Vector3(lxp, 13.2f, lz), topWhite, 26f, 48f, LightType.Spot, Quaternion.Euler(90, 0, 0), 112f);
            // Hero lights: wheel + counter key, PAYOUT sign wash, slot core glow, chute spill
            Lamp(lights, new Vector3(0f, 13f, 22f), new Color(1.0f, 0.80f, 0.55f), 40f, 22f, LightType.Spot, Quaternion.Euler(35, 0, 0), 70f);
            Lamp(lights, new Vector3(0f, -21f, 28.5f), new Color(1.0f, 0.72f, 0.42f), 26f, 16f, LightType.Spot, Quaternion.Euler(30, 0, 0), 80f);
            Lamp(lights, new Vector3(0f, -26.2f, 34f), new Color(1.0f, 0.62f, 0.25f), 14f, 9f);
            Lamp(lights, new Vector3(0f, 11.5f, -24f), new Color(1.0f, 0.78f, 0.50f), 10f, 8f);
            Lamp(lights, new Vector3(0f, VaultLayout.LevelY(3), 6f), new Color(0.62f, 0.56f, 0.95f), 18f, 30f);

            // ---- Service Deck: the operator platform behind the playfield (start, Token Exchange, kiosk) ----
            float bz = VaultLayout.LobbyBackZ, fz = VaultLayout.LobbyFrontZ, lx = VaultLayout.LobbyHalfX;
            string[] backWalls = { "SvcWall", "SvcWallA", "SvcWall", "SvcWallBreaker", "SvcWall", "SvcWallB", "SvcWall", "SvcWall" };
            string[] leftWalls = { "SvcWall", "SvcWallB", "SvcWall", "SvcWallBreaker" };
            string[] rightWalls = { "SvcWall", "SvcWallA", "SvcWall", "SvcWall" };
            for (int i = 0; i < 8; i++) PutSvc(backWalls[i], lobby, new Vector3(-14f + i * 4f, 0, bz), 0f);
            // The side walls stand 2 cm inside the deck edge: the cage's back panels end exactly on x = +-16 and run
            // half a metre into the deck walls, so a flush wall face z-fought with their end caps at the deck corners.
            // (Not 3 cm: that puts the corner posts' faces in one plane with the back wall's end posts.)
            for (int i = 0; i < 4; i++)
            {
                PutSvc(leftWalls[i], lobby, new Vector3(-lx + 0.02f, 0, bz + 2f + i * 4f), 90f);
                PutSvc(rightWalls[i], lobby, new Vector3(lx - 0.02f, 0, bz + 2f + i * 4f), -90f);
            }
            for (int x = 0; x < 16; x++)
                for (int z = 0; z < 8; z++)
                    PutSvc("SvcFloor", lobby, new Vector3(-15f + x * 2f, 0, bz + 1f + z * 2f), 0f);
            for (int x = 0; x < 8; x++)
                for (int z = 0; z < 4; z++)
                    PutSvc("SvcCeil", lobby, new Vector3(-14f + x * 4f, VaultLayout.LobbyCeil, bz + 2f + z * 4f), 0f);
            PutSvc("SvcHatch", lobby, new Vector3(0f, 0f, fz - 0.25f), 0f);
            // Guard rails along the deck lip, leaving the ramp-0 landing (x = -14.5) and the centre open
            foreach (float rx in new[] { -10.6f, -8.6f, -6.6f, 6.6f, 8.6f, 10.6f, 12.6f, 14.6f })
                PutSvc("SvcRail", lobby, new Vector3(rx, 0, fz - 0.25f), 0f);

            Lamp(lights, new Vector3(VaultLayout.DepositPos.x + 0.8f, VaultLayout.LobbyCeil - 0.6f, VaultLayout.DepositPos.z + 2.0f),
                new Color(1.0f, 0.86f, 0.62f), 46f, 16f, LightType.Spot, Quaternion.Euler(76, -18, 0), 68f);
            Lamp(lights, new Vector3(-10.5f, VaultLayout.LobbyCeil - 0.8f, bz + 6.5f),
                new Color(0.95f, 0.62f, 0.42f), 30f, 18f, LightType.Spot, Quaternion.Euler(78, 20, 0), 92f);
            Lamp(lights, new Vector3(-5.2f, VaultLayout.LobbyCeil - 0.9f, bz + 4.2f),
                new Color(1.0f, 0.84f, 0.60f), 24f, 16f);
            Lamp(lights, new Vector3(10.0f, VaultLayout.LobbyCeil - 0.8f, bz + 6.5f),
                new Color(0.40f, 0.80f, 0.95f), 30f, 18f, LightType.Spot, Quaternion.Euler(78, -20, 0), 92f);
            Lamp(lights, new Vector3(0f, 6.6f, -36.5f), new Color(1.0f, 0.80f, 0.52f), 18f, 10f);
            Lamp(lights, new Vector3(0f, 3.2f, -33.2f), new Color(0.25f, 0.95f, 0.90f), 6f, 6f);

            // ---- Hero interactive machines on the Service Deck ----
            var depRoot = new GameObject("DepositStationRoot");
            depRoot.transform.SetParent(mach, false);
            depRoot.transform.position = VaultLayout.DepositPos;
            depRoot.transform.rotation = Quaternion.Euler(0, 22f, 0);
            Put("Machines/DepositMachine", depRoot.transform, Vector3.zero, 0f, true);
            var ds = depRoot.AddComponent<DepositStation>();
            var tray = new GameObject("TrayPoint").transform;
            tray.SetParent(depRoot.transform, false);
            tray.localPosition = new Vector3(0f, 1.32f, 0.58f);
            ds.trayPoint = tray;
            var ledGo = new GameObject("LedCounter");
            ledGo.transform.SetParent(depRoot.transform, false);
            ledGo.transform.localPosition = new Vector3(0f, 2.38f, 0.365f);
            ledGo.transform.localRotation = Quaternion.Euler(0, 180f, 0);
            var tm = ledGo.AddComponent<TextMesh>();
            tm.text = "0000000000";
            tm.fontSize = 54;
            tm.characterSize = 0.036f;
            tm.anchor = TextAnchor.MiddleCenter;
            tm.alignment = TextAlignment.Center;
            tm.color = new Color(1.0f, 0.68f, 0.18f);
            tm.fontStyle = FontStyle.Bold;
            ds.counterText = tm;
            world.mainDeposit = ds;

            var kiosk = Put("Machines/ArcadeKiosk", mach, VaultLayout.KioskPos, -25f, true);
            world.kioskTransform = kiosk.transform;

            // Operator clutter along the deck's back wall
            Put("Machines/SodaMachine",    lobby, new Vector3(-11.2f, 0, bz + 1.05f),   8f, false, false, true);
            Put("Machines/PinballMachine", lobby, new Vector3( -7.8f, 0, bz + 1.45f),  12f, false, false, true);
            Put("Machines/PinballMachine", lobby, new Vector3( -5.4f, 0, bz + 1.45f),   6f, false, false, true);
            Put("Machines/TrophyCase",     lobby, new Vector3( -2.2f, 0, bz + 1.15f),   0f, false, false, true);
            Put("Machines/ArcadeCabRed",   lobby, new Vector3(  1.6f, 0, bz + 1.05f),  -6f, false, false, true);
            Put("Machines/ArcadeCabPink",  lobby, new Vector3(  3.6f, 0, bz + 1.05f),  -2f, false, false, true);
            Put("Machines/ArcadeKiosk",    lobby, new Vector3(  5.6f, 0, bz + 1.05f),  -8f, false, false, true);
            Put("Machines/ArcadeStool",    lobby, new Vector3(  1.8f, 0, bz + 2.45f),  24f, false, false, true);
            Put("Machines/ArcadeStool",    lobby, new Vector3(  5.5f, 0, bz + 2.55f), -18f, false, false, true);
            Put("Machines/TrophyCase",     lobby, new Vector3(  9.2f, 0, bz + 1.15f),   0f, false, false, true);
            string[] cabVariety = { "Machines/ArcadeCabRed", "Machines/ArcadeCabPink", "Machines/ArcadeKiosk" };
            for (int i = 0; i < 3; i++)
            {
                Put(cabVariety[i], lobby, new Vector3(-14.6f, 0, -44.8f + i * 2.6f), 90f, false, false, true);
                Put(cabVariety[(i + 1) % 3], lobby, new Vector3(14.6f, 0, -44.8f + i * 2.6f), -90f, false, false, true);
            }
            Put("Machines/ArcadeStool", lobby, new Vector3(-13.1f, 0, -42.2f), 15f, false, false, true);
            Put("Machines/ArcadeStool", lobby, new Vector3( 13.1f, 0, -44.8f), -35f, false, false, true);

            // Portable Hopper Prefab (hidden template)
            var hopSrc = Put("Machines/PocketHopper", mach, new Vector3(0, -100, 0), 0f, true);
            hopSrc.SetActive(false);
            world.hopperPrefab = hopSrc;

            // ---- 10 buried arcade relics on the shelf decks ----
            var rng = new System.Random(4242);
            Vector3 OnShelf(int fl, float margin, float lift)
            {
                var r = VaultLayout.ShelfRect(fl, margin);
                float zMin = r.z + 3.5f; // clear of the pusher strokes
                float px = Mathf.Lerp(r.x, r.y, (float)rng.NextDouble());
                float pz = Mathf.Lerp(zMin, r.w, (float)rng.NextDouble());
                return new Vector3(px, VaultLayout.LevelY(fl) + lift, pz);
            }
            foreach (var r in Content.Relics)
            {
                var ro = Put("Props/Relic_" + r.id, mach, OnShelf(r.floor, 4f, 0.15f), 0f, true);
                if (ro) world.relicObjs.Add(ro);
            }

            // ---- 8 buried jackpot prize capsules ----
            for (int i = 0; i < 8; i++)
            {
                int fl = i % L;
                var pod = Put("Machines/JackpotPod", mach, OnShelf(fl, 4.5f, 0.4f), i * 45f, true);
                if (pod) world.jackpotPods.Add(pod);
            }

            // ---- Restrained Reflection Probe (keeps coins gleaming metallic while matte walls stay dingy!) ----
            // Box-projected probes for the deck, the upper shelves and the lower shelves keep the chrome reading as chrome
            void Probe(string n, Vector3 c, Vector3 size)
            {
                var probeGo = new GameObject(n);
                probeGo.transform.SetParent(lights);
                probeGo.transform.position = c;
                var probe = probeGo.AddComponent<ReflectionProbe>();
                probe.mode = ReflectionProbeMode.Realtime;
                probe.refreshMode = ReflectionProbeRefreshMode.OnAwake;
                probe.boxProjection = true;
                probe.size = size;
                probe.resolution = 128;
                probe.intensity = 0.8f;
                probe.blendDistance = 2f;
            }
            MergeTiles(decks, "Decks", "Cab_Deck");
            MergeTiles(top, "TopPanels", "Cab_TopPanel");
            MergeTiles(lobby, "SvcTiles", "CabH_SvcFloor", "CabH_SvcCeil", "FloorLobby", "LobbyCeil");
            Probe("ProbeServiceDeck", new Vector3(0f, 3.5f, -40f), new Vector3(34f, 10f, 18f));
            Probe("ProbeUpperShelves", new Vector3(0f, -2f, -17f), new Vector3(66f, 34f, 32f));
            Probe("ProbeLowerShelves", new Vector3(0f, -11f, 16f), new Vector3(66f, 52f, 34f));

            // ---- Gritty Basement Arcade Post-Processing (ACES + subtle restrained Bloom — ZERO godly glow!) ----
            var volGo = new GameObject("PostProcessVolume");
            volGo.transform.SetParent(lights);
            var vol = volGo.AddComponent<Volume>();
            vol.isGlobal = true;
            vol.priority = 10;
            var prof = ScriptableObject.CreateInstance<VolumeProfile>();
            AssetDatabase.CreateAsset(prof, "Assets/Settings/VaultPostProfile.asset");

            var tm2 = prof.Add<Tonemapping>(true);
            tm2.mode.overrideState = true; tm2.mode.value = TonemappingMode.Neutral;

            var bloom = prof.Add<Bloom>(true);
            bloom.threshold.overrideState = true; bloom.threshold.value = 1.05f;
            bloom.intensity.overrideState = true; bloom.intensity.value = 0.32f;
            bloom.scatter.overrideState = true; bloom.scatter.value = 0.52f;
            // Clamp single hot pixels (a coin catching a lamp) so they can't bloom into a flashing blob, and use the
            // bicubic upsample so small highlights don't swim as blocky squares
            bloom.clamp.overrideState = true; bloom.clamp.value = 6f;
            bloom.highQualityFiltering.overrideState = true; bloom.highQualityFiltering.value = true;

            var colorAdj = prof.Add<ColorAdjustments>(true);
            colorAdj.postExposure.overrideState = true; colorAdj.postExposure.value = 0.06f;
            colorAdj.contrast.overrideState = true; colorAdj.contrast.value = 12f;
            colorAdj.saturation.overrideState = true; colorAdj.saturation.value = 12f;

            var vig = prof.Add<Vignette>(true);
            vig.intensity.overrideState = true; vig.intensity.value = 0.22f;
            vig.smoothness.overrideState = true; vig.smoothness.value = 0.35f;

            EditorUtility.SetDirty(prof);
            vol.sharedProfile = prof;
        }

        static void BuildPlayer(World world)
        {
            var pGo = new GameObject("Player");
            pGo.transform.position = VaultLayout.SpawnPos;
            var player = pGo.AddComponent<Player>();
            var tools = pGo.AddComponent<Tools>();

            var camGo = new GameObject("Main Camera") { tag = "MainCamera" };
            camGo.transform.SetParent(pGo.transform, false);
            camGo.transform.localPosition = new Vector3(0, 1.62f, 0);
            var cam = camGo.AddComponent<Camera>();
            cam.nearClipPlane = 0.12f;
            cam.farClipPlane = 320f; // the arcade-hall backdrop cylinder sits 140 m out
            cam.fieldOfView = 76f;
            cam.clearFlags = CameraClearFlags.SolidColor;
            cam.backgroundColor = new Color(0.04f, 0.04f, 0.06f);
            camGo.AddComponent<AudioListener>();
            var uac = camGo.AddComponent<UniversalAdditionalCameraData>();
            uac.renderPostProcessing = true;
            uac.antialiasing = AntialiasingMode.None; // MSAA on desktop/phone; AutoQuality turns FXAA on where MSAA is off
            player.cam = cam;

            // Attach all 5 Blender Hero Tool Viewmodels inside clean zero-rotation Pivots so FBX axis conversion stays intact!
            var vmGo = new GameObject("ViewModel");
            vmGo.transform.SetParent(camGo.transform, false);
            var vm = vmGo.AddComponent<ViewModel>();
            string[] toolModels = { "Tools/Hands", "Tools/Shovel", "Tools/Magnet", "Tools/HopperTool", "Tools/Vortex" };
            for (int i = 0; i < 5; i++)
            {
                var pivot = new GameObject($"ToolPivot_{i}");
                pivot.transform.SetParent(vmGo.transform, false);
                Put(toolModels[i], pivot.transform, Vector3.zero, 0f, false, true);
                // The Vortex is a big two-handed cannon: shrink it a little so it doesn't fill the lower-right quarter
                if (i == 4) pivot.transform.localScale = Vector3.one * 0.82f;
                pivot.SetActive(false);
                vm.models[i] = pivot;
            }

            // Portable Hopper Green Placement Hologram!
            var holoMat = EnsureMat("Assets/Art/Materials/Holo.mat", "OBT/Holo");
            var holo = Put("Machines/PocketHopper", null, Vector3.zero, 0f, false);
            if (holo)
            {
                foreach (var r in holo.GetComponentsInChildren<Renderer>())
                {
                    var ms = new Material[r.sharedMaterials.Length];
                    for (int k = 0; k < ms.Length; k++) ms[k] = holoMat;
                    r.sharedMaterials = ms;
                }
                holo.SetActive(false);
            }
            tools.holoObj = holo;
            tools.holoMat = holoMat;
        }

        static void BuildUi(GameObject sys)
        {
            var textSettings = BuildButtonSpriteAsset();
            var ps = AssetDatabase.LoadAssetAtPath<PanelSettings>("Assets/UI/Panel.asset");
            if (!ps)
            {
                ps = ScriptableObject.CreateInstance<PanelSettings>();
                AssetDatabase.CreateAsset(ps, "Assets/UI/Panel.asset");
            }
            ps.scaleMode = PanelScaleMode.ScaleWithScreenSize;
            ps.referenceResolution = new Vector2Int(1920, 1080);
            ps.match = 0.5f;
            ps.themeStyleSheet = AssetDatabase.LoadAssetAtPath<ThemeStyleSheet>("Assets/Resources/UI/Theme.tss");
            ps.textSettings = textSettings;
            EditorUtility.SetDirty(ps);

            var uiGo = new GameObject("UI");
            var doc = uiGo.AddComponent<UIDocument>();
            doc.panelSettings = ps;
            var ui = uiGo.AddComponent<Ui>();
            ui.doc = doc;
            uiGo.AddComponent<TouchPad>();
        }

        // ---- Palette & Material Binding ----
        [Serializable]
        class PalEntry { public string hex, bump, tex; public float metallic, smooth, emission, texTile; public int texMode; public bool crisp; }

        static void BuildPaletteMaterials()
        {
            propMats = new Dictionary<string, Material>();
            vmMats = new Dictionary<string, Material>();
            var glassMat = EnsureMat("Assets/Art/Materials/Glass.mat", "OBT/Glass", m =>
            {
                m.SetColor("_Color", new Color(0.76f, 0.86f, 0.88f, 0.08f));
                m.SetColor("_Rim", new Color(0.72f, 0.85f, 0.88f, 1f));
            });
            propMats["Glass"] = vmMats["Glass"] = glassMat;

            var bumps = new Dictionary<string, Texture2D>
            {
                ["concrete"] = AssetDatabase.LoadAssetAtPath<Texture2D>("Assets/Art/Textures/ConcreteBump.png"),
                ["metal"]    = AssetDatabase.LoadAssetAtPath<Texture2D>("Assets/Art/Textures/MetalBump.png"),
                ["brick"]    = AssetDatabase.LoadAssetAtPath<Texture2D>("Assets/Art/Textures/BrickBump.png"),
                ["grip"]     = AssetDatabase.LoadAssetAtPath<Texture2D>("Assets/Art/Textures/GripBump.png"),
            };

            string jsonPath = Path.Combine(Application.dataPath, "Art/palette.json");
            if (!File.Exists(jsonPath)) { Debug.LogError("Missing palette.json!"); return; }
            string raw = File.ReadAllText(jsonPath);
            // Parse flat key -> object dictionary cleanly
            foreach (var line in raw.Split('\n'))
            {
                int q1 = line.IndexOf('"');
                if (q1 < 0) continue;
                int q2 = line.IndexOf('"', q1 + 1);
                if (q2 < 0) continue;
                int colon = line.IndexOf(':', q2);
                int brace = line.IndexOf('{', Math.Max(0, colon));
                if (brace < 0) continue;
                string key = line.Substring(q1 + 1, q2 - q1 - 1);
                if (key == "Glass") continue;
                int start = raw.IndexOf("\"" + key + "\"", StringComparison.Ordinal);
                int b0 = raw.IndexOf('{', start);
                int b1 = raw.IndexOf('}', b0);
                if (b0 < 0 || b1 < 0) continue;
                var e = JsonUtility.FromJson<PalEntry>(raw.Substring(b0, b1 - b0 + 1));
                if (e == null || string.IsNullOrEmpty(e.hex)) continue;

                ColorUtility.TryParseHtmlString(e.hex, out Color col);
                int texMode = 0;
                float texTile = 0.30f;
                Texture2D mapTex = null;
                switch (key)
                {
                    case "Poster_Art":       mapTex = AssetDatabase.LoadAssetAtPath<Texture2D>("Assets/Art/Textures/ArcadePoster.png");      texMode = 1; break;
                    case "Poster_Space":     mapTex = AssetDatabase.LoadAssetAtPath<Texture2D>("Assets/Art/Textures/PosterStarBlaster.png"); texMode = 1; break;
                    case "Marquee_Exchange": mapTex = AssetDatabase.LoadAssetAtPath<Texture2D>("Assets/Art/Textures/MarqueeExchange.png");   texMode = 1; break;
                    case "Carpet_80s":       mapTex = AssetDatabase.LoadAssetAtPath<Texture2D>("Assets/Art/Textures/ArcadeCarpet.png");      texMode = 1; break;
                    case "CRT_Game":         mapTex = AssetDatabase.LoadAssetAtPath<Texture2D>("Assets/Art/Textures/ArcadeScreen.png");      texMode = 1; break;
                    case "CRT_Shooter":      mapTex = AssetDatabase.LoadAssetAtPath<Texture2D>("Assets/Art/Textures/ArcadeScreen2.png");     texMode = 1; break;
                    case "Cab_SideArt":      mapTex = AssetDatabase.LoadAssetAtPath<Texture2D>("Assets/Art/Textures/CabinetArt.png");        texMode = 1; break;
                    // Seamless world-space triplanar PBR surface albedo maps (kills flat solid-color Unity cube look!)
                    case "Palace_Indigo":
                    case "Vault_Brick":      mapTex = AssetDatabase.LoadAssetAtPath<Texture2D>("Assets/Art/Textures/WallBrick.png");         texMode = 2; texTile = 0.28f; break;
                    case "Wood_Panel":       mapTex = AssetDatabase.LoadAssetAtPath<Texture2D>("Assets/Art/Textures/WoodPanel.png");         texMode = 2; texTile = 0.44f; break;
                    case "Floor1_Tile":
                    case "Floor2_Tile":
                    case "Floor3_Tile":
                    case "Floor4_Tile":
                    case "Floor5_Tile":
                    case "Vault_Concrete":
                    case "Palace_Navy":
                    case "Palace_Marble":    mapTex = AssetDatabase.LoadAssetAtPath<Texture2D>("Assets/Art/Textures/ConcreteFloor.png");     texMode = 2; texTile = 0.24f; break;
                }
                // Generic textured palette entries (art/blender/pal_*.py: 'tex' + 'mode' + 'tile')
                if (!string.IsNullOrEmpty(e.tex))
                {
                    var t2 = AssetDatabase.LoadAssetAtPath<Texture2D>("Assets/Art/Textures/" + e.tex);
                    if (t2) { mapTex = t2; texMode = e.texMode > 0 ? e.texMode : 1; if (e.texTile > 0f) texTile = e.texTile; }
                    else Debug.LogError($"Palette {key}: missing texture {e.tex}");
                }
                void Init(Material m, bool vm)
                {
                    m.enableInstancing = true;
                    m.SetColor("_Color", col);
                    m.SetFloat("_Metallic", e.metallic);
                    m.SetFloat("_Smooth", e.smooth);
                    m.SetColor("_Emission", e.emission > 0 ? col.linear * e.emission : Color.black);
                    // Small emitters (chase bulbs, indicator lamps) dim with on-screen size so far ones don't twinkle
                    m.SetFloat("_EmitSize", !vm && e.emission > 0 && (key.Contains("Bulb") || key.Contains("Lamp")) ? 0.14f : 0f);
                    if (mapTex && texMode > 0)
                    {
                        m.SetTexture("_MainTex", mapTex);
                        m.SetFloat("_UseTex", texMode);
                        m.SetFloat("_TexTile", texTile);
                    }
                    else
                    {
                        m.SetFloat("_UseTex", 0f);
                    }
                    if (e.bump != null && bumps.TryGetValue(e.bump, out var tex) && tex)
                    {
                        m.SetTexture("_Bump", tex);
                        float bAmt = e.bump == "brick" ? 0.55f : e.bump == "grip" ? 0.52f : 0.36f;
                        m.SetFloat("_BumpAmt", vm ? bAmt * 0.24f : bAmt);
                        m.SetFloat("_Tile", e.bump == "brick" ? 0.55f : e.bump == "grip" ? 1.8f : (vm ? 2.6f : 0.9f));
                    }
                    else
                    {
                        m.SetFloat("_BumpAmt", 0f);
                    }
                    bool keepCrispTex = e.crisp || key == "Poster_Art" || key == "Poster_Space" || key == "Marquee_Exchange" || key == "CRT_Game" || key == "CRT_Shooter";
                    m.SetFloat("_Grunge", e.emission > 0 || keepCrispTex ? 0.04f : (texMode > 0 ? 0.22f : (vm ? 0.16f : 0.44f)));
                    m.SetFloat("_Wear", e.emission > 0 || keepCrispTex ? 0f : (vm ? 0.18f : 0.30f));
                    m.SetColor("_WearColor", new Color(0.54f, 0.50f, 0.44f, 1f));
                    m.SetFloat("_Room", vm ? 0f : 1f);
                    m.SetFloat("_Local", vm ? 1f : 0f);
                    m.SetFloat("_VM", vm ? 1f : 0f);
                    m.SetFloat("_Cull", key == "Dome_Night" ? 0f : 2f);
                }

                propMats[key] = EnsureMat($"Assets/Art/Materials/P_{key}.mat", "OBT/Prop", m => Init(m, false));
                vmMats[key] = EnsureMat($"Assets/Art/Materials/VM_{key}.mat", "OBT/Prop", m => Init(m, true));
            }
        }

        static GameObject Put(string relModel, Transform parent, Vector3 pos, float yaw = 0f, bool shadows = true, bool isVm = false, bool batchStatic = false)
        {
            var src = AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Art/Models/" + relModel + ".fbx");
            if (!src) { Debug.LogError("Missing FBX: " + relModel); return null; }
            var g = (GameObject)PrefabUtility.InstantiatePrefab(src);
            if (parent) g.transform.SetParent(parent, false);
            g.transform.localPosition = pos;
            g.transform.localRotation = Quaternion.Euler(0, yaw, 0) * g.transform.localRotation;
            if (batchStatic)
            {
                foreach (var tf in g.GetComponentsInChildren<Transform>(true))
                    GameObjectUtility.SetStaticEditorFlags(tf.gameObject, StaticEditorFlags.BatchingStatic);
            }
            var dict = isVm ? vmMats : propMats;
            foreach (var r in g.GetComponentsInChildren<Renderer>())
            {
                if (!shadows || isVm) r.shadowCastingMode = ShadowCastingMode.Off;
                var sm = r.sharedMaterials;
                var nm = new Material[sm.Length];
                for (int i = 0; i < sm.Length; i++)
                {
                    string mn = sm[i] ? sm[i].name.Split('.')[0] : "";
                    nm[i] = dict.TryGetValue(mn, out var mapped) ? mapped : (dict.TryGetValue("Vault_Concrete", out var def) ? def : sm[i]);
                }
                r.sharedMaterials = nm;
            }
            return g;
        }

        /// Placeholder geometry for a kit piece whose FBX hasn't been exported yet (local to the piece's pivot).
        struct Box
        {
            public Vector3 center, size, euler;
            public string mat;
            public Box(Vector3 c, Vector3 s, string m, Vector3 e = default) { center = c; size = s; mat = m; euler = e; }
        }

        /// Places a Coin-Pusher kit piece, or a plain box stand-in when its FBX is missing (null = skip quietly).
        static GameObject PutOr(string relModel, Transform parent, Vector3 pos, float yaw, bool shadows, Box? fallback, bool batchStatic = true)
        {
            if (AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Art/Models/" + relModel + ".fbx"))
                return Put(relModel, parent, pos, yaw, shadows, false, batchStatic);
            if (!missingWarned.Contains(relModel)) { missingWarned.Add(relModel); Debug.LogWarning("Kit piece not exported yet, using stand-in: " + relModel); }
            if (fallback == null) return null;
            var b = fallback.Value;
            var g = new GameObject(relModel.Substring(relModel.LastIndexOf('/') + 1) + "_StandIn");
            if (parent) g.transform.SetParent(parent, false);
            g.transform.localPosition = pos;
            g.transform.localRotation = Quaternion.Euler(0, yaw, 0);
            var c = GameObject.CreatePrimitive(PrimitiveType.Cube);
            UnityEngine.Object.DestroyImmediate(c.GetComponent<Collider>());
            c.transform.SetParent(g.transform, false);
            c.transform.localPosition = b.center;
            c.transform.localRotation = Quaternion.Euler(b.euler);
            c.transform.localScale = b.size;
            var r = c.GetComponent<Renderer>();
            if (propMats.TryGetValue(b.mat, out var m) || propMats.TryGetValue("Vault_Concrete", out m)) r.sharedMaterial = m;
            if (!shadows) r.shadowCastingMode = ShadowCastingMode.Off;
            return g;
        }
        static readonly HashSet<string> missingWarned = new HashSet<string>();

        /// Bakes the many small static kit tiles under `parent` whose names start with one of `prefixes` into a few
        /// combined meshes: one renderer per (deck height, 16 m column), with one submesh per material. Cuts about
        /// 1,250 tile renderers to a few dozen, which is most of the scene's culling and draw-call cost.
        static void MergeTiles(Transform parent, string assetName, params string[] prefixes)
        {
            const string dir = "Assets/Art/Generated/Merged";
            if (!AssetDatabase.IsValidFolder("Assets/Art/Generated")) AssetDatabase.CreateFolder("Assets/Art", "Generated");
            if (!AssetDatabase.IsValidFolder(dir)) AssetDatabase.CreateFolder("Assets/Art/Generated", "Merged");
            var groups = new Dictionary<(int y, int cx), Dictionary<Material, List<CombineInstance>>>();
            var shadowOf = new Dictionary<(int y, int cx), ShadowCastingMode>();
            var victims = new List<GameObject>();
            var toLocal = parent.worldToLocalMatrix;
            foreach (Transform child in parent)
            {
                bool hit = false;
                foreach (var pre in prefixes) if (child.name.StartsWith(pre)) { hit = true; break; }
                if (!hit) continue;
                victims.Add(child.gameObject);
                foreach (var mf in child.GetComponentsInChildren<MeshFilter>())
                {
                    var mr = mf.GetComponent<MeshRenderer>();
                    var mesh = mf.sharedMesh;
                    if (!mr || !mesh) continue;
                    var wp = mf.transform.position;
                    var key = (Mathf.RoundToInt(wp.y * 2f), Mathf.FloorToInt((wp.x + 64f) / 16f));
                    if (!groups.TryGetValue(key, out var byMat)) groups[key] = byMat = new Dictionary<Material, List<CombineInstance>>();
                    shadowOf[key] = mr.shadowCastingMode;
                    var mats = mr.sharedMaterials;
                    for (int s = 0; s < mesh.subMeshCount && s < mats.Length; s++)
                    {
                        if (!byMat.TryGetValue(mats[s], out var list)) byMat[mats[s]] = list = new List<CombineInstance>();
                        list.Add(new CombineInstance { mesh = mesh, subMeshIndex = s, transform = toLocal * mf.transform.localToWorldMatrix });
                    }
                }
            }
            int made = 0;
            foreach (var kv in groups)
            {
                var parts = new List<CombineInstance>();
                var mats = new List<Material>();
                foreach (var mk in kv.Value)
                {
                    var sub = new Mesh { indexFormat = IndexFormat.UInt32 };
                    sub.CombineMeshes(mk.Value.ToArray(), true, true);
                    parts.Add(new CombineInstance { mesh = sub, transform = Matrix4x4.identity });
                    mats.Add(mk.Key);
                }
                var merged = new Mesh { indexFormat = IndexFormat.UInt32, name = $"{assetName}_{kv.Key.y}_{kv.Key.cx}" };
                merged.CombineMeshes(parts.ToArray(), false, false);
                merged.RecalculateBounds();
                merged.UploadMeshData(false);
                foreach (var pc in parts) UnityEngine.Object.DestroyImmediate(pc.mesh);
                string path = $"{dir}/{merged.name}.asset";
                AssetDatabase.DeleteAsset(path);
                AssetDatabase.CreateAsset(merged, path);
                var go = new GameObject(merged.name);
                go.transform.SetParent(parent, false);
                go.AddComponent<MeshFilter>().sharedMesh = merged;
                var r = go.AddComponent<MeshRenderer>();
                r.sharedMaterials = mats.ToArray();
                r.shadowCastingMode = shadowOf[kv.Key];
                GameObjectUtility.SetStaticEditorFlags(go, StaticEditorFlags.BatchingStatic);
                made++;
            }
            foreach (var v in victims) UnityEngine.Object.DestroyImmediate(v);
            Debug.Log($"OBT MergeTiles {assetName}: {victims.Count} tiles -> {made} renderers");
        }

        static void SwapMat(GameObject g, string from, string to)
        {
            if (!propMats.TryGetValue(from, out var a) || !propMats.TryGetValue(to, out var b)) return;
            foreach (var r in g.GetComponentsInChildren<Renderer>())
            {
                var sm = r.sharedMaterials;
                for (int i = 0; i < sm.Length; i++) if (sm[i] == a) sm[i] = b;
                r.sharedMaterials = sm;
            }
        }

        /// Service Deck piece, falling back to the matching old lobby piece until CabH_Svc* is exported.
        static GameObject PutSvc(string piece, Transform parent, Vector3 pos, float yaw)
        {
            string rel = "Env/CabH_" + piece;
            if (AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Art/Models/" + rel + ".fbx"))
                return Put(rel, parent, pos, yaw, false, false, true);
            string old = piece switch
            {
                "SvcWall" => "Env/LobbyWall", "SvcWallA" => "Env/LobbyWallPosterA", "SvcWallB" => "Env/LobbyWallPosterB",
                "SvcWallBreaker" => "Env/LobbyWallBreaker", "SvcFloor" => "Env/FloorLobby", "SvcCeil" => "Env/LobbyCeil",
                "SvcHatch" => "Env/LobbyArch", _ => "Env/Rail"
            };
            return Put(old, parent, pos, yaw, false, false, true);
        }

        static Light Lamp(Transform p, Vector3 pos, Color col, float intensity, float range, LightType ty = LightType.Point, Quaternion? rot = null, float spot = 95f)
        {
            var l = new GameObject("Lamp").AddComponent<Light>();
            l.transform.SetParent(p, false);
            l.transform.position = pos;
            l.type = ty;
            l.color = col;
            l.intensity = intensity;
            l.range = range;
            if (rot.HasValue) l.transform.rotation = rot.Value;
            l.spotAngle = spot;
            l.innerSpotAngle = spot * 0.48f;
            l.shadows = LightShadows.None;
            return l;
        }

        static Mesh FindMesh(string fbx, string name)
        {
            foreach (var o in AssetDatabase.LoadAllAssetsAtPath(fbx))
                if (o is Mesh m && m.name == name) return m;
            Debug.LogError($"Mesh {name} missing in {fbx}");
            return null;
        }

        static Material EnsureMat(string path, string shaderName, Action<Material> init = null)
        {
            var sh = Shader.Find(shaderName);
            var m = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (!m) { m = new Material(sh); AssetDatabase.CreateAsset(m, path); }
            if (sh) m.shader = sh;
            init?.Invoke(m);
            EditorUtility.SetDirty(m);
            return m;
        }

        // ---- Inline Button Sprite Atlas (Xbox Controller / Keyboard / Touch) ----
        [Serializable] class Sheet { [Serializable] public class R { public string name; public int x, y, w, h; } public R[] rects; }

        static PanelTextSettings BuildButtonSpriteAsset()
        {
            const string png = "Assets/UI/Buttons.png", at = "Assets/UI/Buttons.asset", st = "Assets/UI/Text.asset";
            var tex = AssetDatabase.LoadAssetAtPath<Texture2D>(png);
            var a = AssetDatabase.LoadAssetAtPath<SpriteAsset>(at);
            if (!a) { a = ScriptableObject.CreateInstance<SpriteAsset>(); AssetDatabase.CreateAsset(a, at); }

            void SetProp(string n, object v)
            {
                const BindingFlags F = BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic;
                for (var t = typeof(SpriteAsset); t != null; t = t.BaseType)
                    if (t.GetProperty(n, F | BindingFlags.DeclaredOnly) is PropertyInfo pi && pi.GetSetMethod(true) != null)
                    { pi.GetSetMethod(true).Invoke(a, new[] { v }); return; }
            }

            var face = new FaceInfo { pointSize = 86, scale = 1, lineHeight = 100, ascentLine = 80, descentLine = -24, capLine = 58, baseline = 0 };
            var glyphs = new List<SpriteGlyph>();
            var chars = new List<SpriteCharacter>();
            string jsonFile = Path.Combine(Application.dataPath, "UI/Buttons.json");
            if (File.Exists(jsonFile))
            {
                foreach (var r in JsonUtility.FromJson<Sheet>(File.ReadAllText(jsonFile)).rects)
                {
                    var g = new SpriteGlyph((uint)glyphs.Count, new GlyphMetrics(r.w, r.h, 7, 95, r.w + 14), new GlyphRect(r.x, r.y, r.w, r.h), 1, 0);
                    glyphs.Add(g);
                    chars.Add(new SpriteCharacter(0xFFFE, g) { name = r.name, scale = 1 });
                }
            }
            SetProp("version", "1.1.0");
            SetProp("faceInfo", face);
            SetProp("spriteSheet", tex);
            SetProp("spriteGlyphTable", glyphs);
            SetProp("spriteCharacterTable", chars);
            var mat = AssetDatabase.LoadAllAssetsAtPath(at).OfType<Material>().FirstOrDefault();
            if (!mat)
            {
                var sh = Shader.Find("Text/Sprite") ?? Shader.Find("Hidden/TextCore/Sprite");
                mat = new Material(sh) { name = "Buttons" };
                AssetDatabase.AddObjectToAsset(mat, a);
            }
            mat.SetTexture("_MainTex", tex);
            SetProp("material", mat);
            a.UpdateLookupTables();
            EditorUtility.SetDirty(a);

            var ts = AssetDatabase.LoadAssetAtPath<PanelTextSettings>(st);
            if (!ts) { ts = ScriptableObject.CreateInstance<PanelTextSettings>(); AssetDatabase.CreateAsset(ts, st); }
            ts.defaultSpriteAsset = a;
            EditorUtility.SetDirty(ts);
            return ts;
        }
    }
}
