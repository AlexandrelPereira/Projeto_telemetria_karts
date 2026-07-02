import ctypes
import os

class LeitorXRK:
    def __init__(self):
        self.id_ficheiro_atual = -1
        caminho_base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        caminho_dll = os.path.join(caminho_base, 'MatLabXRK.dll')
        
        try:
            self.lib = ctypes.CDLL(caminho_dll)
            self._configurar_assinaturas()
        except Exception as e:
            raise RuntimeError(f"Erro fatal: Não foi possível carregar a DLL.\n{e}")

    def _configurar_assinaturas(self):
        self.lib.open_file.argtypes = [ctypes.c_char_p]; self.lib.open_file.restype = ctypes.c_int
        self.lib.close_file_i.argtypes = [ctypes.c_int]; self.lib.close_file_i.restype = ctypes.c_int
        self.lib.get_racer_name.argtypes = [ctypes.c_int]; self.lib.get_racer_name.restype = ctypes.c_char_p
        self.lib.get_track_name.argtypes = [ctypes.c_int]; self.lib.get_track_name.restype = ctypes.c_char_p
        
        self.lib.get_laps_count.argtypes = [ctypes.c_int]; self.lib.get_laps_count.restype = ctypes.c_int
        self.lib.get_lap_info.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.POINTER(ctypes.c_double), ctypes.POINTER(ctypes.c_double)]; self.lib.get_lap_info.restype = ctypes.c_int

        self.lib.get_channels_count.argtypes = [ctypes.c_int]; self.lib.get_channels_count.restype = ctypes.c_int
        self.lib.get_channel_name.argtypes = [ctypes.c_int, ctypes.c_int]; self.lib.get_channel_name.restype = ctypes.c_char_p
        self.lib.get_channel_samples_count.argtypes = [ctypes.c_int, ctypes.c_int]; self.lib.get_channel_samples_count.restype = ctypes.c_int
        self.lib.get_channel_samples.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.POINTER(ctypes.c_double), ctypes.POINTER(ctypes.c_double), ctypes.c_int]; self.lib.get_channel_samples.restype = ctypes.c_int

        self.lib.get_GPS_channels_count.argtypes = [ctypes.c_int]; self.lib.get_GPS_channels_count.restype = ctypes.c_int
        self.lib.get_GPS_channel_name.argtypes = [ctypes.c_int, ctypes.c_int]; self.lib.get_GPS_channel_name.restype = ctypes.c_char_p
        self.lib.get_GPS_channel_samples_count.argtypes = [ctypes.c_int, ctypes.c_int]; self.lib.get_GPS_channel_samples_count.restype = ctypes.c_int
        self.lib.get_GPS_channel_samples.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.POINTER(ctypes.c_double), ctypes.POINTER(ctypes.c_double), ctypes.c_int]; self.lib.get_GPS_channel_samples.restype = ctypes.c_int

        self.lib.get_lap_channel_samples_count.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_int]; self.lib.get_lap_channel_samples_count.restype = ctypes.c_int
        self.lib.get_lap_channel_samples.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.POINTER(ctypes.c_double), ctypes.POINTER(ctypes.c_double), ctypes.c_int]; self.lib.get_lap_channel_samples.restype = ctypes.c_int
        self.lib.get_lap_GPS_channel_samples_count.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_int]; self.lib.get_lap_GPS_channel_samples_count.restype = ctypes.c_int
        self.lib.get_lap_GPS_channel_samples.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.POINTER(ctypes.c_double), ctypes.POINTER(ctypes.c_double), ctypes.c_int]; self.lib.get_lap_GPS_channel_samples.restype = ctypes.c_int

    def abrir_ficheiro(self, caminho_ficheiro):
        if self.id_ficheiro_atual > 0: self.fechar_ficheiro()
        self.id_ficheiro_atual = self.lib.open_file(caminho_ficheiro.encode('utf-8'))
        return self.id_ficheiro_atual > 0

    def fechar_ficheiro(self):
        if self.id_ficheiro_atual > 0:
            self.lib.close_file_i(self.id_ficheiro_atual)
            self.id_ficheiro_atual = -1

    def descodificar(self, bytes_str):
        return bytes_str.decode('utf-8', errors='ignore') if bytes_str else "N/D"

    def obter_info_sessao(self):
        if self.id_ficheiro_atual <= 0: return None
        return {
            "piloto": self.descodificar(self.lib.get_racer_name(self.id_ficheiro_atual)),
            "pista": self.descodificar(self.lib.get_track_name(self.id_ficheiro_atual))
        }
        
    def obter_voltas(self):
        if self.id_ficheiro_atual <= 0: return []
        voltas = []
        for i in range(self.lib.get_laps_count(self.id_ficheiro_atual)):
            ini, dur = ctypes.c_double(), ctypes.c_double()
            self.lib.get_lap_info(self.id_ficheiro_atual, i, ctypes.byref(ini), ctypes.byref(dur))
            voltas.append({'id': i + 1, 'duracao': dur.value})
        return voltas

    def encontrar_sensores(self):
        """Descobre onde estão os canais que nos interessam"""
        id_accel, id_lat, id_lon, id_vel, id_rpm = -1, -1, -1, -1, -1
        id_water, id_exhaust = -1, -1  # OS DOIS NOVOS SENSORES
        
        # 1. Procurar nos Sensores Físicos
        for i in range(self.lib.get_channels_count(self.id_ficheiro_atual)):
            nome = self.lib.get_channel_name(self.id_ficheiro_atual, i)
            if b'AccelerometerX' in nome: id_accel = i
            if b'RPM' in nome: id_rpm = i
            if b'Water Temp' in nome: id_water = i
            if b'Exhaust Temp' in nome: id_exhaust = i

        # 2. Procurar nos Sensores do GPS
        for i in range(self.lib.get_GPS_channels_count(self.id_ficheiro_atual)):
            nome = self.lib.get_GPS_channel_name(self.id_ficheiro_atual, i)
            if b'Lat' in nome: id_lat = i
            if b'Lon' in nome: id_lon = i
            if b'Speed' in nome: id_vel = i
            
        # Repara que agora devolvemos 7 valores em vez de 5!
        return id_accel, id_lat, id_lon, id_vel, id_rpm, id_water, id_exhaust
    
    def obter_dados(self, id_canal, idx_volta=-1, is_gps=False):
        if self.id_ficheiro_atual <= 0 or id_canal < 0: return [], []
        
        if idx_volta == -1: 
            f_cont = self.lib.get_GPS_channel_samples_count if is_gps else self.lib.get_channel_samples_count
            f_ext = self.lib.get_GPS_channel_samples if is_gps else self.lib.get_channel_samples
            cnt = f_cont(self.id_ficheiro_atual, id_canal)
        else: 
            f_cont = self.lib.get_lap_GPS_channel_samples_count if is_gps else self.lib.get_lap_channel_samples_count
            f_ext = self.lib.get_lap_GPS_channel_samples if is_gps else self.lib.get_lap_channel_samples
            cnt = f_cont(self.id_ficheiro_atual, idx_volta, id_canal)

        if cnt <= 0: return [], []
        t_c, v_c = (ctypes.c_double * cnt)(), (ctypes.c_double * cnt)()
        
        if idx_volta == -1: f_ext(self.id_ficheiro_atual, id_canal, t_c, v_c, cnt)
        else: f_ext(self.id_ficheiro_atual, idx_volta, id_canal, t_c, v_c, cnt)

        return list(t_c), list(v_c)