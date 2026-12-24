"""
Elite Head Motion - secousses dans les nuages d'ED Atmospheres

Les nuages n'existent que dans les shaders d'ED Atmospheres. Une petite sonde ajoutée à d3dx.ini
calcule leur densité à la position de la caméra, environ 4 fois par seconde. La DLL du mod la publie
déjà dans sa mémoire partagée ; ce module se contente de la lire (aucune écriture dans le jeu).

Installation de la sonde, jeu fermé, à refaire après chaque mise à jour d'ED Atmospheres :
  py headmotion_clouds.py --install "D:\\...\\Products\\elite-dangerous-odyssey-64"
Autres commandes :
  py headmotion_clouds.py --test      # affiche la densité lue en direct
"""

import math
import os
import random
import struct
import sys
import time

GAME_EXE = "elitedangerous64.exe"
MAP_NAME = "Local\\EDAtmospheresTerrainV2-%d"
MAP_SIZE = 0x190
DATA = 0x10            # 24 lignes de 4 entiers ; la 4e colonne porte la sonde
TAG = 0x31444C43       # "CLD1"
STALE_MS = 2000        # au-delà : jeu en pause, hors planète ou fermé

IS_WINDOWS = os.name == "nt"
if IS_WINDOWS:
    import ctypes
    from ctypes import wintypes


def parse_packet(raw, now_ms):
    """Renvoie (densité, altitude km, base des nuages km), ou None si la sonde est absente ou périmée."""
    version, tick = struct.unpack_from("<I", raw, 4)[0], struct.unpack_from("<Q", raw, 8)[0]
    if version != 2 or not 0 <= now_ms - tick < STALE_MS:
        return None
    if struct.unpack_from("<I", raw, DATA + 12)[0] != TAG:
        return None
    values = tuple(struct.unpack_from("<f", raw, DATA + 16 * row + 12)[0] for row in (1, 2, 3))
    return values if all(math.isfinite(v) for v in values) else None


class CloudReader:
    """Densité du nuage à la caméra, lue dans la mémoire partagée d'ED Atmospheres."""
    def __init__(self):
        self.ok = IS_WINDOWS
        self.density = self.altitude = self.base = 0.0
        self.active = False    # sonde présente et à jour
        self._view = self._handle = None
        self._next_open = self._next_read = 0.0
        self._fresh = 0.0
        if self.ok:
            k = self._k = ctypes.WinDLL("kernel32", use_last_error=True)
            k.OpenFileMappingW.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.LPCWSTR)
            k.OpenFileMappingW.restype = wintypes.HANDLE
            k.MapViewOfFile.argtypes = (wintypes.HANDLE, wintypes.DWORD, wintypes.DWORD, wintypes.DWORD, ctypes.c_size_t)
            k.MapViewOfFile.restype = ctypes.c_void_p
            k.UnmapViewOfFile.argtypes = (ctypes.c_void_p,)
            k.CloseHandle.argtypes = (wintypes.HANDLE,)
            k.CreateToolhelp32Snapshot.argtypes = (wintypes.DWORD, wintypes.DWORD)
            k.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
            k.GetTickCount64.restype = ctypes.c_uint64

    def _game_pids(self):
        class Entry(ctypes.Structure):
            _fields_ = [("dwSize", wintypes.DWORD), ("cntUsage", wintypes.DWORD), ("pid", wintypes.DWORD),
                        ("heap", ctypes.c_size_t), ("module", wintypes.DWORD), ("threads", wintypes.DWORD),
                        ("parent", wintypes.DWORD), ("prio", wintypes.LONG), ("flags", wintypes.DWORD),
                        ("exe", ctypes.c_wchar * 260)]
        k = self._k
        k.Process32FirstW.argtypes = k.Process32NextW.argtypes = (wintypes.HANDLE, ctypes.POINTER(Entry))
        snap = k.CreateToolhelp32Snapshot(2, 0)
        if not snap or snap == ctypes.c_void_p(-1).value:
            return []
        entry, pids = Entry(), []
        entry.dwSize = ctypes.sizeof(Entry)
        more = k.Process32FirstW(snap, ctypes.byref(entry))
        while more:
            if entry.exe.lower() == GAME_EXE:
                pids.append(entry.pid)
            more = k.Process32NextW(snap, ctypes.byref(entry))
        k.CloseHandle(snap)
        return pids

    def _open(self):
        for pid in self._game_pids():
            # Ouverture seule, en lecture : ne crée jamais la zone à la place du mod
            handle = self._k.OpenFileMappingW(4, False, MAP_NAME % pid)
            if not handle:
                continue
            view = self._k.MapViewOfFile(handle, 4, 0, 0, MAP_SIZE)
            if view:
                self._handle, self._view = handle, view
                return
            self._k.CloseHandle(handle)

    def _read(self):
        """Copie cohérente : le compteur est impair pendant l'écriture par le mod."""
        for _ in range(4):
            raw = ctypes.string_at(self._view, MAP_SIZE)
            seq = struct.unpack_from("<I", raw, 0)[0]
            if not seq & 1 and seq and ctypes.c_uint32.from_address(self._view).value == seq:
                return raw
        return None

    def poll(self, now):
        """À appeler à chaque tour ; ne lit que 10 fois par seconde. Renvoie la densité (0 = hors nuage)."""
        if not self.ok or now < self._next_read:
            return self.density
        self._next_read = now + 0.1
        if not self._view:
            if now < self._next_open:
                return self.density
            self._next_open = now + 3.0
            self._fresh = now
            self._open()
        if self._view:
            raw = self._read()
            values = parse_packet(raw, self._k.GetTickCount64()) if raw else None
            if values:
                self.density, self.altitude, self.base = max(0.0, values[0]), values[1], values[2]
                self.active, self._fresh = True, now
            elif now - self._fresh > 1.0:
                self.density, self.active = 0.0, False
            if now - self._fresh > 10.0:
                self.close()   # jeu fermé ou relancé : on cherchera la nouvelle zone
        return self.density

    def close(self):
        if self._view:
            self._k.UnmapViewOfFile(self._view)
            self._k.CloseHandle(self._handle)
        self._view = self._handle = None
        self.density, self.active = 0.0, False


class CloudShaker:
    """Turbulence légère : balancement lent modulé par des rafales, plus un fin tremblement."""
    def __init__(self, noise_cls, channels, rot_channels):
        rng = random.Random()
        self.noise = {ch: (noise_cls(rng), noise_cls(rng)) for ch in channels}
        self.gust = noise_cls(rng)
        self.rot = rot_channels
        self.level = 0.0

    def step(self, dt, density, strength, sc, speed):
        """density : lue par la sonde ; strength : réglage 0-1 ; speed : position des gaz 0-1."""
        target = 1.0 - math.exp(-1.5 * density) if strength > 0 else 0.0
        self.level += (target - self.level) * min(1.0, dt / 0.6)
        gust = 0.6 + 0.4 * self.gust.step(dt, 0.5)
        k = 1.5 * self.level * strength * sc["master"] * gust * (0.4 + 0.6 * min(1.0, max(0.0, speed)))
        out = {}
        for ch, (slow, fast) in self.noise.items():
            n = 0.8 * slow.step(dt, 2.2) + 0.2 * fast.step(dt, 7.0)
            amp = sc["amp_rot_deg"] if ch in self.rot else sc["amp_pos_cm"]
            out[ch] = k * amp * n if sc["enabled"] else 0.0
        return out


# --- Installation de la sonde dans ED Atmospheres -------------------------------------------------
PROBE_DIR = "EliteHeadMotion"
MARK = "; Elite Head Motion : sonde de nuages"

PROBE_MAIN = """
RWTexture2D<float4> Probe:register(u0);
[numthreads(1,1,1)]
void main(){
 Probe[uint2(0,0)]=0;
 syncFlow=syncedFlow(IniParams[78],IniParams[97].z,IniParams[97].y,IniParams[80].w);
 if(!cloudHasNativeAtmosphere()||IniParams.Load(int2(89,0)).y<.5||IniParams.Load(int2(87,0)).x<2.5)return;
 float r=clamp(A[32].x,A[31].z,A[31].w);
 float3 cam=A[3].xyz*A[31].w;
 float altitude=length(cam)-r;
 if(!all(isfinite(cam))||!(r>10)||!(altitude>-20&&altitude<240))return;
 PlanetAtmosphereProfile climate=planetAtmosphereProfile(r);
 float density=cloudDensityLOD(cam,r,true);
 uint count=stormCount(r);
 [loop]for(uint i=1;i<=count;i++){
  float4 c=cellData(i,0),q=cellData(i,1);
  float3 v=cam-c.xyz*(r+climate.cloudBaseKm+q.x*.5);
  [branch]if(dot(v,v)<9*q.y*q.y+q.x*q.x)density=max(density,cellMass(cam,r,climate.cloudBaseKm,i,.05));
 }
 density*=1.30*smoothstep(0,.05,density);
 Probe[uint2(0,0)]=float4(density,altitude,climate.cloudBaseKm,1);
}
"""

PACKET_OLD = "packet[id.xy]=valid ? uint4(mapWords(id.x),0) : 0;"
PACKET_NEW = PACKET_OLD + """
    // Quatrieme colonne, inutilisee par le releve de terrain : sonde de nuages.
    float4 cloud=CloudProbe.Load(int3(0,0,0));
    if(cloud.w>.5 && id.x<4)packet[id.xy]=uint4(valid?mapWords(id.x):uint3(0,0,0),
        id.x==0?0x31444c43u:asuint(id.x==1?cloud.x:id.x==2?cloud.y:cloud.z));"""

BINDINGS = (("cs-cb10", "ResourceFogAtmosphere"), ("cs-t103", "ResourceCloudNoise"),
            ("cs-t108", "ResourceCloudEdgeNoise"), ("cs-t119", "ResourceSharedWeatherAtlas"),
            ("cs-t120", "ps-t120"), ("cs-t121", "ResourceConvectiveCells"), ("cs-t124", "ResourceSurfaceClock"))


class InstallError(Exception):
    pass


def replace_once(text, old, new, what):
    if text.count(old) != 1:
        raise InstallError(f"{what} : version d'ED Atmospheres non reconnue ({text.count(old)} occurrence(s))")
    return text.replace(old, new)


def build_shaders(game):
    """Assemble la sonde à partir des shaders déjà installés (rien n'est redistribué)."""
    def read(path):
        with open(os.path.join(game, *path.split("/")), encoding="utf-8") as f:
            return f.read()
    low, conv = read("VerticalCloudV1/ConvectiveCloudShadowLow.hlsl"), read("VerticalCloudV1/ConvectiveCAFull.hlsl")
    packet = read("GlideV1/TerrainPacket.hlsl")
    entry = "float4 main(float4 pos:SV_Position,float2 uv:TEXCOORD0):SV_Target0{"
    if low.count(entry) != 1:
        raise InstallError("shader des nuages non reconnu")
    lib = low[:low.index(entry)]
    for start, end in (("uint stormCount(", "\n}"), ("float4 cellData(", "\n"),
                       ("float tcPuff(", "\n}"), ("float cellMass(", "\n}")):
        if start not in lib:
            if start not in conv:
                raise InstallError(f"fonction absente : {start}")
            a = conv.index(start)
            lib += conv[a:conv.index(end, a) + len(end)] + "\n"
    register = "RWTexture2D<uint4> packet:register(u0);"
    packet = replace_once(packet, register, "Texture2D<float4> CloudProbe:register(t115);\n" + register, "relevé de terrain")
    packet = replace_once(packet, PACKET_OLD, PACKET_NEW, "relevé de terrain")
    lib = "#pragma warning(disable:3556)\n" + lib   # avertissement sans effet, sinon affiché à chaque lancement
    return {"CloudProbe.hlsl": lib + PROBE_MAIN, "TerrainPacketCloud.hlsl": packet}


def patch_ini(text):
    """Texte de d3dx.ini (fins de ligne \\n) -> version avec la sonde."""
    text = replace_once(text, "\nrun = CustomShaderEDTerrainPacket\n",
                        f"\n{MARK}\nrun = CustomShaderEHMCloudProbe\nrun = CustomShaderEDTerrainPacket\n", "appel du relevé")
    text = replace_once(text, "\n[CustomShaderEDTerrainPacket]\ncs = GlideV1/TerrainPacket.hlsl\n",
                        "\n[CustomShaderEDTerrainPacket]\n"
                        f"cs = {PROBE_DIR}/TerrainPacketCloud.hlsl\n"
                        "ResourceEHMSaveProbe = reference cs-t115\ncs-t115 = reference ResourceEHMCloud\n"
                        "post cs-t115 = reference ResourceEHMSaveProbe\n", "section du relevé")
    for _, res in BINDINGS:
        if res.startswith("Resource") and f"\n[{res}]\n" not in text:
            raise InstallError(f"ressource absente : {res}")
    lines = ["", MARK, "[ResourceEHMCloud]", "type = Texture2D", "width = 1", "height = 1", "mips = 1", "array = 1",
             "msaa = 1", "format = R32G32B32A32_FLOAT", "bind_flags = shader_resource unordered_access", "",
             "[ResourceEHMSaveProbe]", "", "[ResourceEHMSaveU0]", ""]
    for i in range(len(BINDINGS)):
        lines += [f"[ResourceEHMSave{i}]", ""]
    lines += ["[CustomShaderEHMCloudProbe]", f"cs = {PROBE_DIR}/CloudProbe.hlsl"]
    lines += [f"ResourceEHMSave{i} = reference {slot}" for i, (slot, _) in enumerate(BINDINGS)]
    lines += ["ResourceEHMSaveU0 = reference cs-u0"]
    lines += [f"{slot} = reference {res}" for slot, res in BINDINGS]
    lines += ["cs-u0 = ResourceEHMCloud", "dispatch = 1, 1, 1", "post cs-u0 = reference ResourceEHMSaveU0"]
    lines += [f"post {slot} = reference ResourceEHMSave{i}" for i, (slot, _) in enumerate(BINDINGS)]
    return text.rstrip("\n") + "\n" + "\n".join(lines) + "\n"


def install(game):
    ini = os.path.join(game, "d3dx.ini")
    with open(ini, "rb") as f:
        raw = f.read()
    text = raw.decode("utf-8")
    crlf = "\r\n" in text
    text = text.replace("\r\n", "\n")
    if MARK in text:
        print("La sonde est déjà installée.")
        return
    shaders, new = build_shaders(game), patch_ini(text)   # tout est vérifié avant la première écriture
    folder = os.path.join(game, PROBE_DIR)
    os.makedirs(folder, exist_ok=True)
    for name, body in shaders.items():
        with open(os.path.join(folder, name), "w", encoding="utf-8", newline="\n") as f:
            f.write(body)
    tmp = ini + ".tmp"
    with open(tmp, "wb") as f:
        f.write((new.replace("\n", "\r\n") if crlf else new).encode("utf-8"))
    backup = os.path.join(game, time.strftime("d3dx.avant-nuages-%Y%m%d-%H%M%S.ini"))
    os.rename(ini, backup)   # l'original n'est jamais écrasé
    os.rename(tmp, ini)
    print(f"Sonde installée. Fichier précédent : {backup}")


def main():
    if "--install" in sys.argv:
        i = sys.argv.index("--install") + 1
        if i >= len(sys.argv):
            sys.exit("Indiquer le dossier du jeu : py headmotion_clouds.py --install \"...\\elite-dangerous-odyssey-64\"")
        try:
            install(sys.argv[i])
        except (OSError, UnicodeDecodeError, InstallError) as e:
            sys.exit(f"Rien n'a été installé : {e}")
    elif "--test" in sys.argv:
        reader = CloudReader()
        print("Ctrl+C pour quitter.")
        try:
            while True:
                reader.poll(time.perf_counter())
                state = (f"densité {reader.density:5.2f}  altitude {reader.altitude:6.2f} km  base {reader.base:5.2f} km  "
                         f"{'NUAGE' if reader.density > 0.02 else '     '}" if reader.active else "sonde introuvable ou inactive")
                print("\r" + state.ljust(78), end="", flush=True)
                time.sleep(0.1)
        except KeyboardInterrupt:
            print()
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
