import numpy as np
from matplotlib.collections import LineCollection
import matplotlib.colors as mcolors
import matplotlib.patches as patches 


class ProcessadorGrafico:

    def calcular_eixo_x(self, t_sensor, t_gps=None, lon=None, lat=None, modo_x='tempo'):
        """Calcula o array do eixo X (Tempo em segundos OU Distância em metros reais)."""
        import numpy as np

        t_s = np.array(t_sensor, dtype=float)
        if len(t_s) > 0: t_s -= t_s[0] 
        
        if len(t_s) > 1 and np.median(np.diff(t_s)) > 100:
            t_s /= 1000.0

        if modo_x == 'distancia' and t_gps is not None and lon is not None and lat is not None and len(lon) > 0:
            t_g = np.array(t_gps, dtype=float)
            if len(t_g) > 0: t_g -= t_g[0]
            if len(t_g) > 1 and np.median(np.diff(t_g)) > 100:
                t_g /= 1000.0

            # ========================================================
            # MATEMÁTICA GPS: Converter Graus para Metros!
            # ========================================================
            lat_array = np.array(lat, dtype=float)
            lon_array = np.array(lon, dtype=float)
            
            lat_media = np.mean(lat_array)
            fator_lat = 111320.0  # 1 grau de latitude tem cerca de 111.32 km
            fator_lon = 111320.0 * np.cos(np.radians(lat_media)) # A longitude "encolhe" consoante a latitude
            
            dx_m = np.diff(lon_array) * fator_lon
            dy_m = np.diff(lat_array) * fator_lat
            
            dist_passos = np.sqrt(dx_m**2 + dy_m**2)
            dist_acumulada = np.insert(np.cumsum(dist_passos), 0, 0)

            # Sincronizar a distância real do GPS com o relógio do sensor
            eixo_x = np.interp(t_s, t_g, dist_acumulada)
            label_x = "Distância da Pista (metros)"
            titulo_extra = "Distância"
        else:
            eixo_x = t_s
            label_x = "Tempo da volta (s)"
            titulo_extra = "Tempo"

        return eixo_x, label_x, titulo_extra

    def media_movel(self, arr, janela):
        kernel = np.ones(janela)
        soma = np.convolve(arr, kernel, mode='same')
        contagem = np.convolve(np.ones_like(arr), kernel, mode='same')
        return soma / contagem

    def desenhar_pista_fundo(self, ax, lon_total, lat_total):
        if lon_total and lat_total: 
            ax.plot(lon_total, lat_total, color='#444444', linewidth=12, alpha=0.3, zorder=1, label="Pista")
            ax.plot(lon_total, lat_total, color='white', linewidth=0.5, alpha=0.1, zorder=1)

    def desenhar_pista_travagem(self, ax, t_vel, v_vel, t_gps, lon, lat, titulo):
        if not (lon and lat and len(lon) > 2 and len(t_vel) > 0):
            ax.text(0.5, 0.5, 'Sem dados suficientes', color='#ff6b6b',
                    ha='center', va='center')
            ax.axis('off')
            return

        t_g = np.array(t_gps, dtype=float)
        t_v = np.array(t_vel, dtype=float)
        v_v = np.array(v_vel, dtype=float)

        t_g -= t_g[0]
        t_v -= t_v[0]

        if len(t_g) > 1:
            passo_mediano = np.median(np.diff(t_g))
            if passo_mediano > 100:  
                t_g /= 1000.0

        if len(t_v) > 1:
            passo_mediano = np.median(np.diff(t_v))
            if passo_mediano > 100:
                t_v /= 1000.0

        t_v_unicos, indices = np.unique(t_v, return_index=True)
        v_v_unicas = v_v[indices]
        v_vel_sync = np.interp(t_g, t_v_unicos, v_v_unicas)

        v_ms = v_vel_sync / 3.6
        v_ms_suave = self.media_movel(v_ms, 30)

        a_lon = np.gradient(v_ms_suave, t_g)
        g_lon = a_lon / 9.81

        g_lon = np.nan_to_num(g_lon, nan=0.0, posinf=0.0, neginf=0.0)
        g_limpa = np.clip(g_lon, -2.5, 1.5)
        accel_suave = self.media_movel(g_limpa, 50)

        n = min(len(lon), len(lat), len(accel_suave))
        lon, lat, accel_suave = lon[:n], lat[:n], accel_suave[:n]

        pontos = np.array([lon, lat]).T.reshape(-1, 1, 2)
        segmentos = np.concatenate([pontos[:-1], pontos[1:]], axis=1)

        cores_degrade = [
            (0.00, "#8B0000"),
            (0.30, "#FF0000"),
            (0.60, "#F1C40F"),
            (0.80, "#2ECC71"),
            (1.00, "#1A5C35"),
        ]
        cmap_personalizado = mcolors.LinearSegmentedColormap.from_list("Travagem", cores_degrade)
        norm = mcolors.Normalize(vmin=-0.15, vmax=0.05)

        lc = LineCollection(segmentos, cmap=cmap_personalizado, norm=norm,
                            linewidths=5.5, capstyle='projecting', zorder=3)
        lc.set_array(accel_suave[:-1])
        ax.add_collection(lc)
        ax.autoscale()
        ax.plot(lon[0], lat[0], marker='*', color='#00a8ff', markersize=14, zorder=5)
        ax.set_title(f"Zonas de Travagem\n{titulo}", color='white', fontweight='bold')
        ax.axis('equal')
        ax.axis('off')

    def desenhar_pista_com_vetores(self, ax, lon, lat, titulo, mostrar_vetores=True, em_comparacao=False):
        if len(lon) > 2:
            # A linha verde da pista desenha-se SEMPRE
            ax.plot(lon, lat, color='#2ECC71', alpha=0.5, linewidth=2, zorder=2)

            # As setas brancas tornam-se opcionais!
            if mostrar_vetores:
                # O tamanho e o espaçamento mudam dinamicamente!
                passo = 90 if em_comparacao else 70
                scale = 70 if em_comparacao else 40
                width = 0.002 if em_comparacao else 0.004
                headwidth = 3 if em_comparacao else 4

                x_plot = np.array(lon[::passo])
                y_plot = np.array(lat[::passo])

                u = np.diff(x_plot)
                v = np.diff(y_plot)
                u = np.append(u, u[-1] if len(u) > 0 else 0)
                v = np.append(v, v[-1] if len(v) > 0 else 0)

                magnitude = np.sqrt(u**2 + v**2)
                magnitude[magnitude == 0] = 1.0 
                u_norm = u / magnitude
                v_norm = v / magnitude

                ax.quiver(x_plot, y_plot, u_norm, v_norm, color='white', 
                          pivot='mid', zorder=5, scale=scale, width=width, headwidth=headwidth)

            ax.plot(lon[0], lat[0], marker='*', color='#00a8ff', markersize=14, zorder=6)
            ax.set_title(f"Trajetória da Pista\n{titulo}", color='white', fontweight='bold')
            ax.axis('equal')
            ax.axis('off')

    def desenhar_grafico_vel(self, ax, t_vel, v_vel, titulo, t_vel_ref=None, v_vel_ref=None,
                             modo_x='tempo', t_gps=None, lon=None, lat=None,
                             t_gps_ref=None, lon_ref=None, lat_ref=None):
        if t_vel and v_vel and len(t_vel) > 0:

            # 1. DESENHAR A REFERÊNCIA
            if t_vel_ref and v_vel_ref and len(t_vel_ref) > 0:
                x_ref, label_x, _ = self.calcular_eixo_x(t_vel_ref, t_gps_ref, lon_ref, lat_ref, modo_x)
                ax.plot(x_ref, v_vel_ref, color='#ffffff', linewidth=1.5, alpha=0.4, linestyle='--', label="Referência")

            # 2. DESENHAR A VOLTA PRINCIPAL
            x_prin, label_x, titulo_extra = self.calcular_eixo_x(t_vel, t_gps, lon, lat, modo_x)
            v_vel_limpo = self.media_movel(np.array(v_vel, dtype=float), 5)
            ax.plot(x_prin, v_vel_limpo, color='#00a8ff', linewidth=2.0, label="Volta Atual")

            ax.margins(x=0)
            ax.set_title(f"Velocidade ao longo da {titulo_extra}\n{titulo}", color='white', fontweight='bold')
            ax.set_ylabel("Velocidade (km/h)", color="white")
            ax.set_xlabel(label_x, color='white') 
            ax.grid(True, linestyle=":", alpha=0.3, color='white')
            
            if t_vel_ref:
                ax.legend(loc="best", facecolor='#2b2b2b', edgecolor='none', labelcolor='white', framealpha=0.6)
        else:
            ax.text(0.5, 0.5, 'Sem dados de velocidade', color='#ff6b6b', ha='center', va='center', fontweight='bold')
            ax.axis('off')

    def desenhar_grafico_RPM(self, ax, t_rpm, v_rpm, titulo, t_rpm_ref=None, v_rpm_ref=None,
                             modo_x='tempo', t_gps=None, lon=None, lat=None,
                             t_gps_ref=None, lon_ref=None, lat_ref=None):
        import numpy as np
        
        if t_rpm and v_rpm and len(t_rpm) > 0:
            
            # FILTRO: O "Mata-Picos"
            def matar_picos(arr):
                limpo = np.copy(arr)
                for i in range(3, len(arr)-3):
                    vizinhos = [arr[i-3], arr[i-2], arr[i-1], arr[i+1], arr[i+2], arr[i+3]]
                    med = np.median(vizinhos)
                    if abs(med - arr[i]) > 1500:
                        limpo[i] = med
                return limpo

            # 1. DESENHAR A REFERÊNCIA PRIMEIRO
            if t_rpm_ref and v_rpm_ref and len(t_rpm_ref) > 0:
                v_rpm_ref_array = np.array(v_rpm_ref, dtype=float)
                v_rpm_ref_sem_picos = matar_picos(v_rpm_ref_array)
                v_rpm_ref_limpo = self.media_movel(v_rpm_ref_sem_picos, 7)
                
                x_ref, _, _ = self.calcular_eixo_x(t_rpm_ref, t_gps_ref, lon_ref, lat_ref, modo_x)
                ax.plot(x_ref, v_rpm_ref_limpo, color='#ffffff', linewidth=1.5, alpha=0.4, linestyle='--', label="Referência")

            # 2. DESENHAR A VOLTA PRINCIPAL
            v_rpm_array = np.array(v_rpm, dtype=float)
            v_rpm_sem_picos = matar_picos(v_rpm_array)
            v_rpm_limpo = self.media_movel(v_rpm_sem_picos, 7)

            x_prin, label_x, titulo_extra = self.calcular_eixo_x(t_rpm, t_gps, lon, lat, modo_x)
            ax.plot(x_prin, v_rpm_limpo, color='#ff6b6b', linewidth=2.0, label="Volta Atual")
            
            ax.margins(x=0)
            ax.set_title(f"RPM ao longo da {titulo_extra}\n{titulo}", color='white', fontweight='bold')
            ax.set_ylabel("RPM", color="white")
            ax.set_xlabel(label_x, color='white') 
            ax.grid(True, linestyle=":", alpha=0.3, color='white')
            
            if t_rpm_ref:
                # Alterado para "best" e adicionado framealpha para transparência
                ax.legend(loc="best", facecolor='#2b2b2b', edgecolor='none', labelcolor='white', framealpha=0.6)
        else:
            ax.text(0.5, 0.5, '⚠️ Sem dados de RPM', color='#ff6b6b', ha='center', va='center', fontweight='bold')
            ax.axis('off')

    def desenhar_grafico_temperaturas(self, ax, t_sensor, v_water, v_exhaust, titulo,
                                      modo_x='tempo', t_gps=None, lon=None, lat=None):
        import numpy as np
        ax.clear()
        for other_ax in ax.figure.axes:
            if other_ax is not ax and other_ax.bbox.bounds == ax.bbox.bounds:
                other_ax.remove()
                
        tem_dados = t_sensor and len(t_sensor) > 0 and ((v_water and len(v_water) > 0) or (v_exhaust and len(v_exhaust) > 0))
        
        if tem_dados:
            x_prin, label_x, titulo_extra = self.calcular_eixo_x(t_sensor, t_gps, lon, lat, modo_x)
            
            ax.margins(x=0)
            ax.set_title(f"Saúde do Motor ao longo da {titulo_extra}\n{titulo}", color='white', fontweight='bold')
            ax.set_xlabel(label_x, color='white') 
            ax.grid(True, linestyle=":", alpha=0.3, color='white')

            ax.set_ylabel("Temp. Água (°C)", color="#00a8ff", fontweight='bold')
            ax.tick_params(axis='y', colors="#00a8ff")
            if v_water and len(v_water) > 0:
                v_water_limpo = self.media_movel(np.array(v_water, dtype=float), 10)
                ax.plot(x_prin, v_water_limpo, color='#00a8ff', linewidth=2.0)

            if v_exhaust and len(v_exhaust) > 0:
                ax2 = ax.twinx()
                ax2.margins(x=0)
                ax2.set_ylabel("Temp. Escape EGT (°C)", color="#ff9f43", fontweight='bold')
                ax2.tick_params(axis='y', colors="#ff9f43")
                
                v_exhaust_limpo = self.media_movel(np.array(v_exhaust, dtype=float), 10)
                ax2.plot(x_prin, v_exhaust_limpo, color='#ff9f43', linewidth=2.0)
                
                for spine in ax2.spines.values(): spine.set_color('#2a2a38')
                ax2.spines["top"].set_visible(False)
                ax2.spines["bottom"].set_visible(False)
                ax2.spines["left"].set_visible(False)
        else:
            ax.text(0.5, 0.5, '⚠️ Sem dados de Temperatura', color='#ff6b6b', ha='center', va='center', fontweight='bold')
            ax.axis('off')

    def iniciar_cursores(self, ax_pista, ax_pista_ref, ax_vel, ax_rpm, ax_delta):
        cursor_mapa, = ax_pista.plot([], [], 'o', color='#f1c40f', markersize=10, markeredgecolor='white', markeredgewidth=2, zorder=20)
        
        cursor_mapa_ref = None
        if ax_pista_ref is not None:
            cursor_mapa_ref, = ax_pista_ref.plot([], [], 'o', color='#ffffff', markersize=10, markeredgecolor='#f1c40f', markeredgewidth=2, zorder=20)

        linha_vel = ax_vel.axvline(x=0, color='#f1c40f', linestyle='--', linewidth=1.5, alpha=0) if ax_vel else None
        linha_rpm = ax_rpm.axvline(x=0, color='#f1c40f', linestyle='--', linewidth=1.5, alpha=0) if ax_rpm else None
        linha_delta = ax_delta.axvline(x=0, color='#f1c40f', linestyle='--', linewidth=1.5, alpha=0) if ax_delta else None

        return cursor_mapa, cursor_mapa_ref, linha_vel, linha_rpm, linha_delta

    def obter_limites_setores(self, voltas_data):
        import numpy as np
        N_PONTOS = 500
        perfis_acel = []

        voltas_para_calculo = voltas_data[3:] if len(voltas_data) > 3 else voltas_data

        for volta in voltas_para_calculo:
            t_gps, lon, lat = volta['t_gps'], volta['lon'], volta['lat']
            if not lon or len(lon) <= 2: continue

            dx = np.diff(lon)
            dy = np.diff(lat)
            dist_passos = np.sqrt(dx**2 + dy**2)
            dist_acumulada = np.insert(np.cumsum(dist_passos), 0, 0)
            dist_total = dist_acumulada[-1]
            if dist_total == 0: continue
            dist_norm = dist_acumulada / dist_total

            t_g = np.array(t_gps, dtype=float)
            t_g -= t_g[0]
            if len(t_g) > 1 and np.median(np.diff(t_g)) > 100:
                t_g /= 1000.0
            dt = np.gradient(t_g)
            dt[dt <= 0] = 0.01
            v_gps = np.insert(dist_passos, 0, 0) / dt
            v_gps_suave = self.media_movel(v_gps, 20)
            a_gps = np.gradient(v_gps_suave) / dt
            a_gps_suave = self.media_movel(a_gps, 15)

            eixo_uniforme = np.linspace(0, 1, N_PONTOS)
            a_interp = np.interp(eixo_uniforme, dist_norm, a_gps_suave)
            perfis_acel.append(a_interp)

        if not perfis_acel:
            return 0.333, 0.666

        perfil_medio = np.mean(perfis_acel, axis=0)
        idx_33 = int(N_PONTOS * 0.333)
        idx_66 = int(N_PONTOS * 0.666)

        janela_frente = 20
        margem = N_PONTOS - 15

        while idx_33 < margem and np.mean(perfil_medio[idx_33 : idx_33 + janela_frente]) < 0.0: idx_33 += 1
        while idx_66 < margem and np.mean(perfil_medio[idx_66 : idx_66 + janela_frente]) < 0.0: idx_66 += 1

        return idx_33 / N_PONTOS, idx_66 / N_PONTOS
        
    def calcular_tempos_setores(self, t_gps, lon, lat, frac_33, frac_66):
        if not lon or not t_gps: return 0.0, 0.0, 0.0
        n = min(len(t_gps), len(lon), len(lat))
        if n <= 2: return 0.0, 0.0, 0.0

        t_gps, lon, lat = t_gps[:n], lon[:n], lat[:n]
        dx, dy = np.diff(lon), np.diff(lat)
        dist_passos = np.sqrt(dx**2 + dy**2)
        dist_acumulada = np.insert(np.cumsum(dist_passos), 0, 0)
        dist_norm = dist_acumulada / dist_acumulada[-1]

        idx_33 = np.argmin(np.abs(dist_norm - frac_33))
        idx_66 = np.argmin(np.abs(dist_norm - frac_66))

        t_g = np.array(t_gps, dtype=float)
        if len(t_g) > 1 and np.median(np.diff(t_g)) > 100: t_g /= 1000.0

        t1 = t_g[idx_33] - t_g[0]
        t2 = t_g[idx_66] - t_g[idx_33]
        t3 = t_g[-1] - t_g[idx_66]
        return t1, t2, t3

    def desenhar_pista_setores(self, ax, t_gps, lon, lat, titulo, frac_33, frac_66):
        n = min(len(t_gps), len(lon), len(lat))
        if n <= 2:
            ax.text(0.5, 0.5, 'Sem dados suficientes', color='#ff6b6b', ha='center', va='center')
            ax.axis('off')
            return

        t_gps, lon, lat = t_gps[:n], lon[:n], lat[:n]
        dx, dy = np.diff(lon), np.diff(lat)
        dist_passos = np.sqrt(dx**2 + dy**2)
        dist_acumulada = np.insert(np.cumsum(dist_passos), 0, 0)
        dist_norm = dist_acumulada / dist_acumulada[-1]

        idx_33 = np.argmin(np.abs(dist_norm - frac_33))
        idx_66 = np.argmin(np.abs(dist_norm - frac_66))

        setores = np.zeros(len(lon))
        setores[:idx_33] = 1
        setores[idx_33:idx_66] = 2
        setores[idx_66:] = 3

        pontos = np.array([lon, lat]).T.reshape(-1, 1, 2)
        segmentos = np.concatenate([pontos[:-1], pontos[1:]], axis=1)

        cores_setores = ['#00a8ff', '#9c88ff', '#fbc531']
        cmap_setores = mcolors.ListedColormap(cores_setores)
        norm = mcolors.BoundaryNorm([0.5, 1.5, 2.5, 3.5], cmap_setores.N)

        lc = LineCollection(segmentos, cmap=cmap_setores, norm=norm,
                            linewidths=5.5, capstyle='butt', zorder=3)
        lc.set_array(setores[:-1])
        ax.add_collection(lc)

        mudancas = np.where(np.diff(setores) > 0)[0]
        for idx in mudancas:
            ax.plot(lon[idx], lat[idx], marker='|', color='white', markersize=20, markeredgewidth=3, zorder=4)

        ax.plot(lon[0], lat[0], marker='*', color='white', markersize=14, zorder=5)
        ax.set_title(f"Análise de Setores\n{titulo}", color='white', fontweight='bold')
        ax.axis('equal')
        ax.axis('off')

    def desenhar_grafico_delta(self, ax, t_gps, lon, lat, t_gps_ref, lon_ref, lat_ref):
        import numpy as np
        if not (t_gps and lon and lat and t_gps_ref and lon_ref and lat_ref):
            ax.text(0.5, 0.5, '⚠️ Escolhe uma Volta de Referência\npara ver o Delta', color='#636e72', ha='center', va='center', fontweight='bold')
            ax.axis('off')
            return

        lat_media = np.mean(lat)
        fator_lat = 111320.0
        fator_lon = 111320.0 * np.cos(np.radians(lat_media))

        dx_m = np.diff(lon) * fator_lon
        dy_m = np.diff(lat) * fator_lat
        dist_passos = np.sqrt(dx_m**2 + dy_m**2)
        dist_acumulada = np.insert(np.cumsum(dist_passos), 0, 0)

        dx_ref_m = np.diff(lon_ref) * fator_lon
        dy_ref_m = np.diff(lat_ref) * fator_lat
        dist_passos_ref = np.sqrt(dx_ref_m**2 + dy_ref_m**2)
        dist_acumulada_ref = np.insert(np.cumsum(dist_passos_ref), 0, 0)

        distancia_maxima = min(dist_acumulada[-1], dist_acumulada_ref[-1])
        distancia_comum = np.linspace(0, distancia_maxima, 500)

        t_relativo = np.array(t_gps) - t_gps[0]
        t_relativo_ref = np.array(t_gps_ref) - t_gps_ref[0]

        tempo_interp = np.interp(distancia_comum, dist_acumulada, t_relativo)
        tempo_interp_ref = np.interp(distancia_comum, dist_acumulada_ref, t_relativo_ref)

        delta_tempo = tempo_interp - tempo_interp_ref

        ax.axhline(0, color='white', linewidth=1, linestyle='--')
        ax.fill_between(distancia_comum, 0, delta_tempo, where=(delta_tempo <= 0), color='#2ECC71', alpha=0.5, interpolate=True)
        ax.fill_between(distancia_comum, 0, delta_tempo, where=(delta_tempo > 0), color='#ff6b6b', alpha=0.5, interpolate=True)
        ax.plot(distancia_comum, delta_tempo, color='white', linewidth=1.5)

        ax.margins(x=0)
        ax.set_title("Delta de Tempo (s)", color='white', fontweight='bold', fontsize=11)
        ax.set_ylabel("Delta", color="white")
        ax.set_xlabel("Distância da Pista (metros)", color='white') 
        ax.grid(True, linestyle=":", alpha=0.3, color='white')

    def desenhar_trajetoria_referencia(self, ax, lon_ref, lat_ref):
        if lon_ref and lat_ref and len(lon_ref) > 0:
            ax.plot(lon_ref, lat_ref, color='white', linewidth=1.5, linestyle='--', alpha=0.8, zorder=4)
    
    def desenhar_resumo_sessao(self, ax, stats):
        ax.clear()
        ax.set_facecolor('#2b2b2b')
        ax.axis('off')

        ax.text(0.5, 0.92, "RESUMO GERAL DA SESSÃO", color='#f1c40f', fontsize=20, weight='bold', ha='center', va='center', transform=ax.transAxes)

        def criar_cartao(x, y, titulo, valor, cor_valor):
            cartao = patches.FancyBboxPatch(
                (x - 0.20, y - 0.11), 0.40, 0.22,
                boxstyle="round,pad=0.02,rounding_size=0.05",
                linewidth=1, edgecolor='#444444', facecolor='#1a1a24',
                transform=ax.transAxes, zorder=1
            )
            ax.add_patch(cartao)
            ax.text(x, y + 0.05, titulo, color='#7a7a9a', fontsize=10, weight='bold', ha='center', transform=ax.transAxes, zorder=2)
            ax.text(x, y - 0.05, valor, color=cor_valor, fontsize=24, weight='bold', ha='center', transform=ax.transAxes, zorder=2)

        criar_cartao(0.26, 0.72, "TOTAL DE VOLTAS", f"{stats['total_voltas']}", "#00a8ff")
        criar_cartao(0.26, 0.44, "VOLTA MAIS RÁPIDA", f"{stats['melhor']:.2f} s", "#2ecc71")
        criar_cartao(0.26, 0.16, "VOLTA IDEAL (Teórica)", f"{stats['ideal']:.2f} s", "#ff9ff3")
        
        criar_cartao(0.74, 0.72, "TEMPO MÉDIO", f"{stats['media']:.2f} s", "#9c88ff")
        criar_cartao(0.74, 0.44, "CONSISTÊNCIA (VARIAÇÃO)", f"± {stats['consistencia']:.2f} s", "#fbc531")
        criar_cartao(0.74, 0.16, "VELOCIDADE MÁXIMA", f"{stats['vmax']:.1f} km/h", "#f1f2f6")
    
    def desenhar_grafico_forca_g(self, ax, v_lat, v_lon, t_gps, t_vel, v_vel):
        ax.clear()
        ax.set_facecolor('#2b2b2b') 
        ax.set_title("Força G", color="#f1c40f", weight='bold', pad=10)
        
        t_g = np.array(t_gps)
        t_g = t_g - t_g[0]
        v_ln = np.array(v_lon)
        v_lt = np.array(v_lat)
        t_v = np.array(t_vel)
        t_v = t_v - t_v[0]
        v_v = np.array(v_vel)

        v_vel_sync = np.interp(t_g, t_v, v_v)
        v_ms = v_vel_sync / 3.6

        dt = np.gradient(t_g)
        dt[dt == 0] = 0.001

        a_lon = np.gradient(v_ms) / dt
        g_lon = a_lon / 9.81
        dx = np.gradient(v_ln)
        dy = np.gradient(v_lt)

        angulo = np.unwrap(np.arctan2(dy, dx))
        omega = np.gradient(angulo) 

        a_lat = v_ms * omega
        g_lat = (a_lat / 9.81) * -1

        circulo1 = patches.Circle((0, 0), radius=1.0, color='gray', fill=False, linestyle='--', alpha=0.4)
        circulo2 = patches.Circle((0, 0), radius=1.5, color='white', fill=False, linestyle='--', alpha=0.2)
        ax.add_patch(circulo1)
        ax.add_patch(circulo2)
        
        ax.scatter(g_lat, g_lon, s=4, c=np.sqrt(g_lat**2 + g_lon**2), cmap='plasma', alpha=0.7)
        
        ax.set_xlim(-1.5, 1.5)
        ax.set_ylim(-1.5, 1.5)
        ax.axhline(0, color='gray', linewidth=0.5)
        ax.axvline(0, color='gray', linewidth=0.5)
        ax.set_xlabel("Força Lateral (G)", color='white')
        ax.set_ylabel("Força Lon. (G)", color='white')
        ax.tick_params(colors='white')

    # =================================================================
    # MÓDULOS DE DASHBOARD
    # =================================================================
    def desenhar_evolucao_tempos(self, ax, voltas_ids, tempos):
        ax.axis('on') 
        ax.tick_params(colors='white')
        for spine in ax.spines.values(): spine.set_color('#2b2b2b')
        ax.spines['bottom'].set_color('white')
        ax.spines['left'].set_color('white')
        
        ax.set_title("EVOLUÇÃO DOS TEMPOS", color='#f1c40f', weight='bold', pad=10)
        ax.plot(voltas_ids, tempos, color='#00a8ff', linewidth=2, marker='o', zorder=2)
        
        idx_melhor = tempos.index(min(tempos))
        ax.plot(voltas_ids[idx_melhor], min(tempos), color='#2ecc71', marker='*', markersize=15, zorder=5)
        
        margem = max(1.0, (max(tempos) - min(tempos)) * 0.2)
        ax.set_ylim(min(tempos) - margem, max(tempos) + margem)
        ax.set_xticks(voltas_ids)

    def desenhar_podio_sessao(self, ax, voltas_ids, tempos):
        ax.text(0.5, 0.9, "PÓDIO DA SESSÃO (TOP 3)", color='#f1c40f', fontsize=14, weight='bold', ha='center', transform=ax.transAxes)
        
        dados_ordenados = sorted(zip(tempos, voltas_ids))
        top3 = dados_ordenados[:3]
        
        cores = ['#FFD700', '#C0C0C0', '#CD7F32'] 
        y_pos = [0.65, 0.40, 0.15]
        
        for i, (t, v) in enumerate(top3):
            ax.text(0.15, y_pos[i], f"{i+1}º", color=cores[i], fontsize=22, weight='bold', transform=ax.transAxes, va='center')
            ax.text(0.35, y_pos[i], f"Volta {v}", color='white', fontsize=14, transform=ax.transAxes, va='center')
            delta = f"+{t - top3[0][0]:.3f}s" if i > 0 else "Melhor Tempo"
            ax.text(0.85, y_pos[i], f"{t:.2f}s\n({delta})", color=cores[i], fontsize=12, weight='bold', ha='center', va='center', transform=ax.transAxes)

    def desenhar_desconstrucao_setores(self, ax, s_real, s_ideal):
        ax.set_title("MELHOR VOLTA REAL vs VOLTA IDEAL", color='#f1c40f', weight='bold', pad=10)
        
        labels = ['Volta Ideal', 'Melhor Volta']
        dados = [s_ideal, s_real]
        cores = ['#00a8ff', '#9c88ff', '#fbc531'] 
        y_pos = [0, 1]
        
        for i, (setores, label) in enumerate(zip(dados, labels)):
            x_start = 0
            ax.text(0, y_pos[i] + 0.35, label, color='white', fontsize=11, weight='bold')
            for j, val in enumerate(setores):
                ax.barh(y_pos[i], val, left=x_start, height=0.5, color=cores[j], edgecolor='#2b2b2b')
                
                # Texto base com o Setor e o Tempo
                texto_bloco = f"S{j+1}\n{val:.2f}s"
                
                # Se for a barra da 'Melhor Volta', calcula e adiciona a diferença na linha de baixo
                if label == 'Melhor Volta':
                    delta = val - s_ideal[j]
                    if delta > 0.005:
                        texto_bloco += f"\n(+{delta:.2f}s)"
                
                ax.text(x_start + val/2, y_pos[i], texto_bloco, color='white', fontsize=9, ha='center', va='center', weight='bold')
                x_start += val
        
        ax.set_ylim(-0.5, 1.8)
        ax.set_xlim(0, max(sum(s_real), sum(s_ideal)) * 1.05)
        
    def desenhar_donut_aceleracao(self, ax, p_acc, p_brk, p_cst):
        import matplotlib.pyplot as plt
        ax.axis('on')
        ax.set_title("Uso dos Pedais", color='white', fontweight='bold', pad=10)
        
        labels = ['Aceleração', 'Travagem', 'Inércia']
        sizes = [p_acc, p_brk, p_cst]
        colors = ['#2ecc71', '#e74c3c', '#95a5a6']
        explode = (0.05, 0.05, 0.05) 
        
        wedges, texts, autotexts = ax.pie(sizes, explode=explode, labels=labels, colors=colors, 
                                          autopct='%1.1f%%', startangle=90, textprops=dict(color="w", fontsize=8))
        
        centre_circle = plt.Circle((0,0),0.70,fc='#1a1a24')
        ax.add_artist(centre_circle)
        ax.axis('equal')

    def desenhar_trajetoria_referencia(self, ax, lon_ref, lat_ref):
        """Desenha apenas a linha tracejada da trajetória de referência sobreposta."""
        if lon_ref is not None and len(lon_ref) > 0:
            # Traço tracejado branco com alpha para não tapar a principal
            ax.plot(lon_ref, lat_ref, color='white', linewidth=1.5, linestyle='--', alpha=0.6, zorder=4, label="Ref")
    
    def desenhar_velocimetro(self, ax, valor, valor_max, titulo, unidade, cor_arco):
        """Desenha um mostrador digital semicircular moderno para a simulação."""
        ax.clear()
        ax.set_facecolor('#1a1a24')  # Fundo correspondente ao BG_CARD
        ax.axis('off')
        
        # Tratar limites para evitar que o arco quebre
        valor_limpo = min(max(0, valor), valor_max)
        porcentagem = valor_limpo / valor_max
        
        # 1. Desenhar o arco de fundo (Cinza Escuro)
        # Centro em (0.5, 0.3), Raio 0.35, de 0 a 180 graus (semicírculo superior)
        bg_arco = patches.Wedge((0.5, 0.3), 0.35, 0, 180, width=0.05, color='#2a2a38', zorder=1)
        ax.add_patch(bg_arco)
        
        # 2. Desenhar o arco de progresso dinâmico (Colorido)
        if porcentagem > 0:
            angulo_inicio = max(0, 180 - (porcentagem * 180))
            progress_arco = patches.Wedge((0.5, 0.3), 0.35, angulo_inicio, 180, width=0.05, color=cor_arco, zorder=2)
            ax.add_patch(progress_arco)
            
        # 3. Textos informativos centralizados
        # Valor numérico gigante
        texto_valor = f"{valor_limpo:.1f}" if unidade == "km/h" else f"{int(valor_limpo)}"
        ax.text(0.5, 0.28, texto_valor, color='white', fontsize=26, weight='bold', ha='center', va='center')
        
        # Unidade de medida (abaixo do valor)
        ax.text(0.5, 0.10, unidade, color='#7a7a9a', fontsize=10, weight='bold', ha='center', va='center')
        
        # Título do manómetro (acima do arco)
        ax.text(0.5, 0.72, titulo.upper(), color='#f1c40f', fontsize=11, weight='bold', ha='center', va='center')
        
        # Forçar limites estáveis para o canvas do matplotlib
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)