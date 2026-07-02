import os
import math
import customtkinter as ctk
from tkinter import filedialog, messagebox
import traceback
import numpy as np

from Modulos.leitor_xrk import LeitorXRK
from Modulos.interface import JanelaPrincipal
from Modulos.processamento import ProcessadorGrafico 
from Modulos.historico import GestorHistorico

class AppControlador:
    def __init__(self):
        try:
            self.motor = LeitorXRK()
        except Exception as e:
            messagebox.showerror("Erro Crítico", str(e))
            exit()
            
        self.processador = ProcessadorGrafico()
        self.gestor_hist = GestorHistorico()
            
        self.app = JanelaPrincipal(
            comando_abrir_ficheiro=self.abrir_ficheiro,
            comando_mudar_volta=self.mudar_volta,
            comando_mudar_vista=self.mudar_vista,
            comando_mudar_modo=self.mudar_modo,
            comando_carregar_historico=self.carregar_do_historico,
            comando_mudar_grafico_resumo=self.mudar_vista,
            comando_play_simulacao=self.iniciar_parar_simulacao,
            comando_mudar_eixo_x=self.mudar_volta
        )

        self.btn_filtro_voltas = ctk.CTkButton(
            self.app.seletor_vista.master,
            text="Selecione as Voltas ▼",
            command=self.toggle_menu_filtro,
            fg_color="#f1c40f",
            text_color="#111118",
            hover_color="#d4ac0d",
            font=("Arial", 11, "bold"),
            width=200
        )

        self.app.combo_historico.configure(command=None)
        self.atualizar_ui_historico()
        self.app.combo_historico.set("Escolher sessão...")
        self.app.combo_historico.configure(command=self.carregar_do_historico)
        
        self.voltas = []
        self.voltas_incluidas = []  
        self.menu_filtro_aberto = None  
        
        self.id_accel = self.id_lat = self.id_lon = self.id_vel = self.id_rpm = -1
        self.id_water = self.id_exhaust = -1 
        self.em_sessao_completa = False
        self.opcoes_voltas_str = []
        
        self.simulacao_ativa = False
        self.idx_animacao = 0

        self.cid_movimento = None
        self.cursor_mapa = self.cursor_mapa_ref = None
        self.cursor_vel = self.cursor_rpm = self.cursor_delta = None
        
        self.tempo_gps_atual = self.lon_atual = self.lat_atual = []
        self.tempo_gps_ref = self.lon_ref = self.lat_ref = []

        self.frac_33, self.frac_66 = 0.333, 0.666

    def iniciar(self):
        self.app.mainloop()

    def mudar_modo(self, modo_selecionado):
        # 1. Gerir as opções de voltas (remover Sessão Completa se necessário)
        if getattr(self, 'opcoes_voltas_str', None):
            opcoes_so_voltas = self.opcoes_voltas_str[1:] 
            if modo_selecionado in ["Comparação", "Simulação"]:
                self.app.combo_voltas.configure(values=opcoes_so_voltas)
                if self.app.combo_voltas.get() == "Sessão Completa":
                    self.app.combo_voltas.set(opcoes_so_voltas[0] if opcoes_so_voltas else "")
            else:
                self.app.combo_voltas.configure(values=self.opcoes_voltas_str)

        # Configurar visibilidade do painel de referência
        if modo_selecionado in ["Comparação", "Simulação"]:
            self.app.lbl_seletor_ref.pack(fill="x", padx=16, pady=(12, 2))
            self.app.combo_voltas_ref.pack(fill="x", padx=12, pady=(0, 4))
        else:
            self.app.lbl_seletor_ref.pack_forget()
            self.app.combo_voltas_ref.pack_forget()
            
        if modo_selecionado == "Simulação":
            self.app.frame_simulacao.pack(fill="x", padx=12, pady=8)
            
            if hasattr(self.app, 'combo_indiv_cima'): self.app.combo_indiv_cima.pack_forget()
            if hasattr(self.app, 'combo_indiv_baixo'): self.app.combo_indiv_baixo.pack_forget()
        else:
            self.app.frame_simulacao.pack_forget()
            
            if hasattr(self.app, 'combo_indiv_cima'): self.app.combo_indiv_cima.pack(side="right", padx=10, pady=5)
            if hasattr(self.app, 'combo_indiv_baixo'): self.app.combo_indiv_baixo.pack(side="right", padx=10, pady=5)
            
        self.mudar_volta()

    def mudar_vista(self, valor_selecionado=None):
        self.mudar_volta()

    def toggle_menu_filtro(self):
        if self.menu_filtro_aberto and self.menu_filtro_aberto.winfo_exists():
            self.menu_filtro_aberto.destroy()
            self.menu_filtro_aberto = None
            return

        if not self.voltas:
            messagebox.showwarning("Aviso", "Tens de carregar uma sessão primeiro!")
            return

        janela = ctk.CTkToplevel(self.app)
        janela.overrideredirect(True)
        self.menu_filtro_aberto = janela

        x = self.btn_filtro_voltas.winfo_rootx()
        y = self.btn_filtro_voltas.winfo_rooty() + self.btn_filtro_voltas.winfo_height()
        janela.geometry(f"230x300+{x}+{y}")
        janela.configure(fg_color="#2b2b2b")

        scroll_frame = ctk.CTkScrollableFrame(janela, fg_color="#2b2b2b", corner_radius=0)
        scroll_frame.pack(fill="both", expand=True, padx=2, pady=2)

        def atualizar_texto_indicador():
            ativas = sum(self.voltas_incluidas)
            self.btn_filtro_voltas.configure(text=f"Voltas: {ativas}/{len(self.voltas)} Ativas ▼")

        def on_check_toggle(index, cb_var):
            self.voltas_incluidas[index] = cb_var.get()
            atualizar_texto_indicador()
            self.mudar_volta()

        for i, v in enumerate(self.voltas, start=1):
            cb_var = ctk.BooleanVar(value=self.voltas_incluidas[i-1])
            texto_cb = f"Volta {i} ({v['duracao']:.2f}s)"
            if i <= 2 and len(self.voltas) > 3:
                texto_cb += " (Warm-up)"

            cb = ctk.CTkCheckBox(
                scroll_frame,
                text=texto_cb,
                variable=cb_var,
                command=lambda idx=i-1, var=cb_var: on_check_toggle(idx, var),
                text_color="white",
                fg_color="#f1c40f",
                hover_color="#d4ac0d",
                font=("Arial", 10)
            )
            cb.pack(anchor="w", pady=5, padx=12)

        janela.lift()

    def mudar_volta(self, selecao=None):
            try:
                self.simulacao_ativa = False
                self.idx_animacao = 0
                self.app.btn_play.configure(text="▶ INICIAR SIMULAÇÃO", fg_color="#2ecc71")
                t_temp_ref = v_water_ref = v_exhaust_ref = None

                modo_atual = self.app.modo_analise.get()
                self.app.preparar_layout(modo_atual)

                selecao_atual = self.app.combo_voltas.get()
                selecao_ref = self.app.combo_voltas_ref.get()

                _, lat_total = self.motor.obter_dados(self.id_lat, -1, is_gps=True)
                _, lon_total = self.motor.obter_dados(self.id_lon, -1, is_gps=True)
                self.processador.desenhar_pista_fundo(self.app.ax_pista, lon_total, lat_total)

                if selecao_atual == "Sessão Completa":
                    idx_volta = -1
                    titulo = "(Sessão Completa)"
                    num_sequencial_ui = 0
                else:
                    num_sequencial_ui = int(selecao_atual.split(' ')[1]) 
                    volta_objeto = self.voltas[num_sequencial_ui - 1]
                    idx_volta = volta_objeto['id'] - 1
                    titulo = f"(Volta {num_sequencial_ui})"
                    
                referencias = []
                idx_ref = -1
                num_ref_ui = 0  
                
                if selecao_ref != "Nenhuma" and modo_atual in ["Comparação", "Simulação"]:
                    num_ref_ui = int(selecao_ref.split(' ')[1])
                    volta_ref_objeto = self.voltas[num_ref_ui - 1]
                    idx_ref = volta_ref_objeto['id'] - 1

                t_accel, v_accel = self.motor.obter_dados(self.id_accel, idx_volta, is_gps=False)
                t_gps, v_lat = self.motor.obter_dados(self.id_lat, idx_volta, is_gps=True)
                _, v_lon = self.motor.obter_dados(self.id_lon, idx_volta, is_gps=True)
                t_vel, v_vel_raw = self.motor.obter_dados(self.id_vel, idx_volta, is_gps=True)
                v_vel = [v * 3.6 for v in v_vel_raw] if v_vel_raw else []
                t_rpm, v_rpm = self.motor.obter_dados(self.id_rpm, idx_volta, is_gps=False)
                t_temp, v_water = self.motor.obter_dados(self.id_water, idx_volta, is_gps=False)
                _, v_exhaust = self.motor.obter_dados(self.id_exhaust, idx_volta, is_gps=False)
                t_temp_ref, v_water_ref = self.motor.obter_dados(self.id_water, idx_ref, is_gps=False)
                _, v_exhaust_ref = self.motor.obter_dados(self.id_exhaust, idx_ref, is_gps=False)
                self.v_vel_sim = v_vel
                self.v_rpm_sim = v_rpm

                n = min(len(t_gps), len(v_lon), len(v_lat))
                t_gps = t_gps[:n]; v_lon = v_lon[:n]; v_lat = v_lat[:n]

                if n > 0:
                    t_g_norm = np.array(t_gps, dtype=float)
                    t_g_norm -= t_g_norm[0]
                    if len(t_g_norm) > 1 and np.median(np.diff(t_g_norm)) > 100: t_g_norm /= 1000.0

                    if len(t_vel) > 0 and len(v_vel) > 0:
                        t_v_norm = np.array(t_vel, dtype=float)
                        t_v_norm -= t_v_norm[0]
                        if len(t_v_norm) > 1 and np.median(np.diff(t_v_norm)) > 100: t_v_norm /= 1000.0
                        self.v_vel_sim = np.interp(t_g_norm, t_v_norm, v_vel)
                    else:
                        self.v_vel_sim = np.zeros_like(t_g_norm)

                    if len(t_rpm) > 0 and len(v_rpm) > 0:
                        t_r_norm = np.array(t_rpm, dtype=float)
                        t_r_norm -= t_r_norm[0]
                        if len(t_r_norm) > 1 and np.median(np.diff(t_r_norm)) > 100: t_r_norm /= 1000.0
                        self.v_rpm_sim = np.interp(t_g_norm, t_r_norm, v_rpm)
                    else:
                        self.v_rpm_sim = np.zeros_like(t_g_norm)
                else:
                    self.v_vel_sim = []
                    self.v_rpm_sim = []

                t_vel_ref = v_vel_ref = t_rpm_ref = v_rpm_ref = None
                t_gps_ref = v_lon_ref = v_lat_ref = None
                t_accel_ref = v_accel_ref = None

                if idx_ref != -1:
                    t_accel_ref, v_accel_ref = self.motor.obter_dados(self.id_accel, idx_ref, is_gps=False)
                    t_vel_ref, v_vel_ref_raw = self.motor.obter_dados(self.id_vel, idx_ref, is_gps=True)
                    v_vel_ref = [v * 3.6 for v in v_vel_ref_raw] if v_vel_ref_raw else []
                    t_rpm_ref, v_rpm_ref = self.motor.obter_dados(self.id_rpm, idx_ref, is_gps=False)
                    t_gps_ref, v_lat_ref = self.motor.obter_dados(self.id_lat, idx_ref, is_gps=True)
                    _, v_lon_ref = self.motor.obter_dados(self.id_lon, idx_ref, is_gps=True)

                    n_ref = min(len(t_gps_ref), len(v_lon_ref), len(v_lat_ref))
                    t_gps_ref = t_gps_ref[:n_ref]; v_lon_ref = v_lon_ref[:n_ref]; v_lat_ref = v_lat_ref[:n_ref]
                    
                    referencias.append({
                        'v_lon': v_lon_ref, 'v_lat': v_lat_ref, 't_gps': t_gps_ref,
                        't_vel': t_vel_ref, 'v_vel': v_vel_ref, 't_rpm': t_rpm_ref, 'v_rpm': v_rpm_ref
                    })

                if idx_volta != -1: 
                    self.em_sessao_completa = False
                    self.app.alternar_elementos_interface(sessao_completa=False)
                    
                    t_s1, t_s2, t_s3 = self.processador.calcular_tempos_setores(
                        t_gps, v_lon, v_lat, self.frac_33, self.frac_66
                    )
                    self.app.atualizar_setores(f"{t_s1:.2f}s", f"{t_s2:.2f}s", f"{t_s3:.2f}s")
                else: 
                    self.em_sessao_completa = True
                    self.app.alternar_elementos_interface(sessao_completa=True)
                    # CORREÇÃO: Remover visualmente a barra inferior dos setores ocultando os textos na Sessão Completa
                    self.app.atualizar_setores("", "", "")

                vista_escolhida = self.app.seletor_vista.get()
                modo_atual = self.app.modo_analise.get()
                modo_eixo_x = "distancia" if self.app.seletor_eixo_x.get() == "Distância" else "tempo"
                
                if idx_volta == -1:
                    self.btn_filtro_voltas.pack(side="left", padx=16, pady=8)
                    
                    voltas_ids = []
                    tempos = []
                    melhor_s1, melhor_s2, melhor_s3 = 999.0, 999.0, 999.0
                    
                    for i, v in enumerate(self.voltas, start=1):
                        if v['duracao'] > 0:
                            if len(self.voltas_incluidas) > (i-1) and self.voltas_incluidas[i-1]:
                                voltas_ids.append(i)  
                                tempos.append(v['duracao'])
                                t_g, v_lt = self.motor.obter_dados(self.id_lat, v['id'] - 1, is_gps=True)
                                _, v_ln = self.motor.obter_dados(self.id_lon, v['id'] - 1, is_gps=True)

                                n_v = min(len(t_g), len(v_ln), len(v_lt))
                                t_g = t_g[:n_v]; v_ln = v_ln[:n_v]; v_lt = v_lt[:n_v]

                                s1, s2, s3 = self.processador.calcular_tempos_setores(
                                    t_g, v_ln, v_lt, self.frac_33, self.frac_66
                                )
                                if 0 < s1 < melhor_s1: melhor_s1 = s1  
                                if 0 < s2 < melhor_s2: melhor_s2 = s2  
                                if 0 < s3 < melhor_s3: melhor_s3 = s3  

                    if tempos:
                        volta_ideal = melhor_s1 + melhor_s2 + melhor_s3
                        if volta_ideal >= 999.0: volta_ideal = min(tempos)
                        
                        estatisticas = {
                            'total_voltas': len(tempos), 'melhor': min(tempos), 'ideal': volta_ideal,
                            'media': sum(tempos) / len(tempos), 'consistencia': np.std(tempos),
                            'vmax': max(v_vel) if v_vel and len(v_vel) > 0 else 0
                        }
                        self.processador.desenhar_resumo_sessao(self.app.ax_pista, estatisticas)
                        
                        idx_melhor_tempo = tempos.index(min(tempos))
                        id_melhor_volta = voltas_ids[idx_melhor_tempo]
                        
                        t_g_best, v_lt_best = self.motor.obter_dados(self.id_lat, id_melhor_volta - 1, is_gps=True)
                        _, v_ln_best = self.motor.obter_dados(self.id_lon, id_melhor_volta - 1, is_gps=True)

                        n_best = min(len(t_g_best), len(v_ln_best), len(v_lt_best))
                        t_g_best = t_g_best[:n_best]; v_ln_best = v_ln_best[:n_best]; v_lt_best = v_lt_best[:n_best]

                        s1_best, s2_best, s3_best = self.processador.calcular_tempos_setores(
                            t_g_best, v_ln_best, v_lt_best, self.frac_33, self.frac_66
                        )

                        t_v_best, v_v_best = self.motor.obter_dados(self.id_vel, id_melhor_volta - 1, is_gps=True)
                        accel_count, brake_count, coast_count = 0, 0, 0
                        if v_v_best and len(v_v_best) > 1:
                            for j in range(1, len(v_v_best)):
                                delta_v = v_v_best[j] - v_v_best[j-1]
                                if delta_v > 0.05: accel_count += 1
                                elif delta_v < -0.05: brake_count += 1
                                else: coast_count += 1
                            total_pts = accel_count + brake_count + coast_count
                            p_acc, p_brk, p_cst = (accel_count/total_pts)*100, (brake_count/total_pts)*100, (coast_count/total_pts)*100
                        else:
                            p_acc, p_brk, p_cst = 33, 33, 34
                            
                        def pintar_modulo_escolhido(escolha, eixo):
                            eixo.clear()
                            eixo.set_facecolor('#2b2b2b')
                            eixo.axis('off') 
                            if escolha == "Evolução dos Tempos": self.processador.desenhar_evolucao_tempos(eixo, voltas_ids, tempos)
                            elif escolha == "Pódio da Sessão (Top 3)": self.processador.desenhar_podio_sessao(eixo, voltas_ids, tempos)
                            elif escolha == "Desconstrução de Setores": self.processador.desenhar_desconstrucao_setores(eixo, [s1_best, s2_best, s3_best], [melhor_s1, melhor_s2, melhor_s3])

                        pintar_modulo_escolhido(self.app.combo_resumo_cima.get(), self.app.ax_grafico)
                        pintar_modulo_escolhido(self.app.combo_resumo_baixo.get(), self.app.ax_grafico_rpm)
                        if getattr(self.app, 'ax_grafico_delta', None):
                            self.app.ax_grafico_delta.clear()
                            self.app.ax_grafico_delta.set_facecolor('#2b2b2b')
                            self.app.ax_grafico_delta.axis('off')
                else:
                    self.btn_filtro_voltas.pack(side="left", padx=16, pady=8)
                    self.btn_filtro_voltas.pack_forget()
                    if self.menu_filtro_aberto and self.menu_filtro_aberto.winfo_exists():
                        self.menu_filtro_aberto.destroy()
                        self.menu_filtro_aberto = None
                        
                    mostrar_setas = (self.app.switch_vetores.get() == 1)

                    self.processador.desenhar_pista_fundo(self.app.ax_pista, lon_total, lat_total)
                    if "Travagem" in vista_escolhida or "Travagens" in vista_escolhida:
                        self.processador.desenhar_pista_travagem(self.app.ax_pista, t_vel, v_vel_raw, t_gps, v_lon, v_lat, titulo)
                    elif "Setores" in vista_escolhida:
                        self.processador.desenhar_pista_setores(self.app.ax_pista, t_gps, v_lon, v_lat, titulo, self.frac_33, self.frac_66)
                    else:
                        self.processador.desenhar_pista_com_vetores(self.app.ax_pista, v_lon, v_lat, titulo, 
                                                                                mostrar_vetores=mostrar_setas, 
                                                                                em_comparacao=(modo_atual == "Comparação"))

                    if modo_atual == "Comparação" and idx_ref != -1 and len(referencias) > 0:
                        if vista_escolhida == "Trajetória":
                            self.processador.desenhar_trajetoria_referencia(self.app.ax_pista, referencias[0]['v_lon'], referencias[0]['v_lat'])
                        else:
                            if getattr(self.app, 'ax_pista_ref', None):
                                titulo_ref = f"(Volta {num_ref_ui})"  
                                self.processador.desenhar_pista_fundo(self.app.ax_pista_ref, lon_total, lat_total) 
                                if "Travagem" in vista_escolhida or "Travagens" in vista_escolhida:
                                    self.processador.desenhar_pista_travagem(self.app.ax_pista_ref, referencias[0]['t_vel'], referencias[0]['v_vel'], referencias[0]['t_gps'], referencias[0]['v_lon'], referencias[0]['v_lat'], titulo_ref)
                                elif "Setores" in vista_escolhida:
                                    self.processador.desenhar_pista_setores(self.app.ax_pista_ref, referencias[0]['t_gps'], referencias[0]['v_lon'], referencias[0]['v_lat'], titulo_ref, self.frac_33, self.frac_66)
                                else:
                                    self.processador.desenhar_pista_com_vetores(self.app.ax_pista_ref, referencias[0]['v_lon'], referencias[0]['v_lat'], titulo_ref, mostrar_vetores=mostrar_setas)

                    if modo_atual == "Comparação":
                        self.app.ax_grafico.clear()
                        self.app.ax_grafico_rpm.clear()
                        
                        escolha_esquerda = self.app.combo_indiv_baixo.get()
                        if escolha_esquerda == "Gráfico de Velocidade":
                            self.processador.desenhar_grafico_vel(
                                self.app.ax_grafico, t_vel, v_vel, titulo, t_vel_ref, v_vel_ref,
                                modo_x=modo_eixo_x, t_gps=t_gps, lon=v_lon, lat=v_lat,
                                t_gps_ref=t_gps_ref, lon_ref=v_lon_ref, lat_ref=v_lat_ref
                            )
                        elif escolha_esquerda == "Gráfico de RPM":
                            self.processador.desenhar_grafico_RPM(
                                self.app.ax_grafico, t_rpm, v_rpm, titulo, t_rpm_ref, v_rpm_ref,
                                modo_x=modo_eixo_x, t_gps=t_gps, lon=v_lon, lat=v_lat,
                                t_gps_ref=t_gps_ref, lon_ref=v_lon_ref, lat_ref=v_lat_ref
                            )
                        elif escolha_esquerda == "Informações de Kart":
                            self.processador.desenhar_grafico_temperaturas(
                                self.app.ax_grafico, t_temp, v_water, v_exhaust, titulo,
                                modo_x=modo_eixo_x, t_gps=t_gps, lon=v_lon, lat=v_lat
                            )
                        elif escolha_esquerda == "Diagrama G-G":
                            self.processador.desenhar_grafico_forca_g(self.app.ax_grafico, v_lat, v_lon, t_gps, t_vel, v_vel)

                        escolha_direita = self.app.combo_indiv_cima.get()
                        if escolha_direita == "Gráfico de Velocidade":
                            self.processador.desenhar_grafico_vel(
                                self.app.ax_grafico_rpm, t_vel, v_vel, titulo, t_vel_ref, v_vel_ref,
                                modo_x=modo_eixo_x, t_gps=t_gps, lon=v_lon, lat=v_lat,
                                t_gps_ref=t_gps_ref, lon_ref=v_lon_ref, lat_ref=v_lat_ref
                            )
                        elif escolha_direita == "Gráfico de RPM":
                            self.processador.desenhar_grafico_RPM(
                                self.app.ax_grafico_rpm, t_rpm, v_rpm, titulo, t_rpm_ref, v_rpm_ref,
                                modo_x=modo_eixo_x, t_gps=t_gps, lon=v_lon, lat=v_lat,
                                t_gps_ref=t_gps_ref, lon_ref=v_lon_ref, lat_ref=v_lat_ref
                            )
                        elif escolha_direita == "Informações de Kart":
                            t_t_r = locals().get('t_temp_ref', None)
                            v_w_r = locals().get('v_water_ref', None)
                            v_e_r = locals().get('v_exhaust_ref', None)
                            
                            if idx_ref != -1 and t_t_r is not None:
                                self.processador.desenhar_grafico_temperaturas(
                                    self.app.ax_grafico_rpm, t_t_r, v_w_r, v_e_r, f"(Volta {num_ref_ui} - Ref)", 
                                    modo_x=modo_eixo_x, t_gps=t_gps_ref, lon=v_lon_ref, lat=v_lat_ref
                                )
                            else:
                                self.app.ax_grafico_rpm.text(0.5, 0.5, ' Sem dados de motor da Referência', color='#ff6b6b', ha='center', va='center', fontweight='bold')
                                self.app.ax_grafico_rpm.axis('off')
                        elif escolha_direita == "Diagrama G-G":
                            if idx_ref != -1 and t_gps_ref is not None:
                                self.processador.desenhar_grafico_forca_g(self.app.ax_grafico_rpm, v_lat_ref, v_lon_ref, t_gps_ref, t_vel_ref, v_vel_ref)
                            else:
                                self.app.ax_grafico_rpm.text(0.5, 0.5, ' Sem dados de Força G da Referência', color='#ff6b6b', ha='center', va='center', fontweight='bold')
                                self.app.ax_grafico_rpm.axis('off')

                        self.processador.desenhar_grafico_delta(self.app.ax_grafico_delta, t_gps, v_lon, v_lat, t_gps_ref, v_lon_ref, v_lat_ref)
                    
                    elif modo_atual == "Simulação":
                        self.app.ax_grafico.clear()
                        self.app.ax_grafico_rpm.clear()
                        if getattr(self.app, 'ax_grafico_delta', None):
                            self.app.ax_grafico_delta.clear()
                        
                        self.processador.desenhar_grafico_vel(
                            self.app.ax_grafico, t_vel, v_vel, titulo, t_vel_ref, v_vel_ref,
                            modo_x=modo_eixo_x, t_gps=t_gps, lon=v_lon, lat=v_lat,
                            t_gps_ref=t_gps_ref, lon_ref=v_lon_ref, lat_ref=v_lat_ref
                        )
                        self.processador.desenhar_grafico_RPM(
                            self.app.ax_grafico_rpm, t_rpm, v_rpm, titulo, t_rpm_ref, v_rpm_ref,
                            modo_x=modo_eixo_x, t_gps=t_gps, lon=v_lon, lat=v_lat,
                            t_gps_ref=t_gps_ref, lon_ref=v_lon_ref, lat_ref=v_lat_ref
                        )
                        self.processador.desenhar_grafico_delta(self.app.ax_grafico_delta, t_gps, v_lon, v_lat, t_gps_ref, v_lon_ref, v_lat_ref)
                        
                        v_inicial = v_vel[0] if v_vel else 0
                        r_inicial = v_rpm[0] if v_rpm else 0
                        self.processador.desenhar_velocimetro(self.app.ax_vel_dial, v_inicial, 120.0, "Velocidade Instantânea", "km/h", "#00d4ff")
                        self.processador.desenhar_velocimetro(self.app.ax_rpm_dial, r_inicial, 15000.0, "Rotações do Motor", "RPM", "#ff6b6b")

                    else:
                        def pintar_modulo_indiv(escolha, eixo):
                            eixo.clear()
                            eixo.set_facecolor('#2b2b2b')
                            if escolha == "Gráfico de Velocidade":
                                self.processador.desenhar_grafico_vel(eixo, t_vel, v_vel, titulo, modo_x=modo_eixo_x, t_gps=t_gps, lon=v_lon, lat=v_lat)
                            elif escolha == "Gráfico de RPM":
                                self.processador.desenhar_grafico_RPM(eixo, t_rpm, v_rpm, titulo, modo_x=modo_eixo_x, t_gps=t_gps, lon=v_lon, lat=v_lat)
                            elif escolha == "Informações de Kart":
                                self.processador.desenhar_grafico_temperaturas(eixo, t_temp, v_water, v_exhaust, titulo, modo_x=modo_eixo_x, t_gps=t_gps, lon=v_lon, lat=v_lat)
                            elif escolha == "Diagrama G-G":
                                self.processador.desenhar_grafico_forca_g(eixo, v_lat, v_lon, t_gps, t_vel, v_vel)
                                
                        pintar_modulo_indiv(self.app.combo_indiv_cima.get(), self.app.ax_grafico)
                        pintar_modulo_indiv(self.app.combo_indiv_baixo.get(), self.app.ax_grafico_rpm)

                if idx_volta == -1:
                    tempo_str = "Sessão Inteira"
                    vmax_str = vmin_str = "-- km/h"
                    self.app.atualizar_stats(tempo_str, vmax_str, vmin_str)
                else:
                    volta_atual = self.voltas[num_sequencial_ui - 1] if num_sequencial_ui <= len(self.voltas) else None
                    tempo_str = f"{volta_atual['duracao']:.2f} s" if volta_atual else "-- s"  
                    vmax_str = f"{max(v_vel):.1f} km/h" if v_vel else "-- km/h"
                    vmin_str = f"{min(v_vel):.1f} km/h" if v_vel else "-- km/h"

                    if modo_atual == "Comparação" and len(referencias) > 0:
                        volta_ref_obj = self.voltas[num_ref_ui - 1] if num_ref_ui <= len(self.voltas) else None
                        tempo_ref_str = f"{volta_ref_obj['duracao']:.2f} s" if volta_ref_obj else "-- s"
                        
                        v_vel_ref = referencias[0]['v_vel']
                        vmax_ref_str = f"{max(v_vel_ref):.1f} km/h" if v_vel_ref else "-- km/h"
                        vmin_ref_str = f"{min(v_vel_ref):.1f} km/h" if v_vel_ref else "-- km/h"
                        
                        rs1, rs2, rs3 = self.processador.calcular_tempos_setores(
                            referencias[0]['t_gps'], referencias[0]['v_lon'], referencias[0]['v_lat'], self.frac_33, self.frac_66
                        )
                        
                        self.app.atualizar_stats(tempo_str, vmax_str, vmin_str, tempo_ref_str, vmax_ref_str, vmin_ref_str)
                        self.app.atualizar_setores(f"{t_s1:.2f}s", f"{t_s2:.2f}s", f"{t_s3:.2f}s", f"{rs1:.2f}s", f"{rs2:.2f}s", f"{rs3:.2f}s")
                    else:
                        self.app.atualizar_stats(tempo_str, vmax_str, vmin_str)
                        self.app.atualizar_setores(f"{t_s1:.2f}s", f"{t_s2:.2f}s", f"{t_s3:.2f}s")  

                if v_vel and len(v_vel) > 0: vmax_str, vmin_str = f"{max(v_vel):.1f} km/h", f"{min(v_vel):.1f} km/h"
                else: vmax_str = vmin_str = "-- km/h"
                self.app.atualizar_stats(tempo_str, vmax_str, vmin_str)

                if getattr(self, 'cid_movimento', None):
                    self.app.figura.canvas.mpl_disconnect(self.cid_movimento)
                    self.cid_movimento = None

                if t_vel and len(t_vel) > 0 and t_gps and len(t_gps) > 0 and not getattr(self, 'em_sessao_completa', False):
                    self.eixo_x_atual, _, _ = self.processador.calcular_eixo_x(t_gps, t_gps, v_lon, v_lat, modo_eixo_x)
                    
                    t_g_arr = np.array(t_gps, dtype=float)
                    t_g_arr -= t_g_arr[0]
                    if len(t_g_arr) > 1 and np.median(np.diff(t_g_arr)) > 100:
                        t_g_arr /= 1000.0
                    self.tempo_gps_atual = t_g_arr

                    self.lon_atual = v_lon
                    self.lat_atual = v_lat
                    
                    self.eixo_x_ref, self.tempo_gps_ref, self.lon_ref, self.lat_ref = [], [], [], []
                    if t_gps_ref and len(t_gps_ref) > 0 and modo_atual in ["Comparação", "Simulação"]:
                        eixo_x_r, _, _ = self.processador.calcular_eixo_x(t_gps_ref, t_gps_ref, v_lon_ref, v_lat_ref, modo_eixo_x)
                        self.eixo_x_ref = eixo_x_r
                        
                        t_g_ref_arr = np.array(t_gps_ref, dtype=float)
                        t_g_ref_arr -= t_g_ref_arr[0]
                        if len(t_g_ref_arr) > 1 and np.median(np.diff(t_g_ref_arr)) > 100:
                            t_g_ref_arr /= 1000.0
                        self.tempo_gps_ref = t_g_ref_arr
                        self.lon_ref, self.lat_ref = v_lon_ref, v_lat_ref
                    
                    self.cursor_mapa, self.cursor_mapa_ref, self.cursor_vel, self.cursor_rpm, self.cursor_delta = self.processador.iniciar_cursores(
                        self.app.ax_pista, getattr(self.app, 'ax_pista_ref', None), self.app.ax_grafico, self.app.ax_grafico_rpm, getattr(self.app, 'ax_grafico_delta', None)
                    )
                    self.cid_movimento = self.app.figura.canvas.mpl_connect('motion_notify_event', self.ao_mover_rato)

                    if modo_atual == "Simulação" and idx_ref != -1:
                        self.cursor_mapa_ref, = self.app.ax_pista.plot([], [], 'o', zorder=19)

                    if modo_atual == "Simulação":
                        self.cronometro_texto = self.app.ax_pista.text(
                            0.05, 0.05, "00:00.00", color='#f1c40f', fontsize=16, weight='bold',
                            ha='left', va='bottom', transform=self.app.ax_pista.transAxes,
                            bbox=dict(facecolor='#111118', alpha=0.85, edgecolor='#2a2a38', boxstyle='round,pad=0.4', linewidth=1.5)
                        )
                    
                self.app.canvas.draw()
                
            except Exception as e:
                messagebox.showerror("Crash", traceback.format_exc())

    def ao_mover_rato(self, event):
        if self.simulacao_ativa or getattr(self, 'eixo_x_atual', None) is None: return

        eixos_validos = [self.app.ax_grafico, self.app.ax_grafico_rpm]
        if getattr(self.app, 'ax_grafico_delta', None): eixos_validos.append(self.app.ax_grafico_delta)

        if event.inaxes in eixos_validos:
            valor_x_rato = event.xdata
            if valor_x_rato is None: return
            
            modo = self.app.modo_analise.get()
            
            if self.cursor_vel:
                if modo in ["Individual", "Simulação"] and "Força" in self.app.combo_indiv_cima.get():
                    self.cursor_vel.set_alpha(0)
                else:
                    self.cursor_vel.set_xdata([valor_x_rato])
                    self.cursor_vel.set_alpha(0.8)
            
            if self.cursor_rpm:
                if modo in ["Individual", "Simulação"] and "Força" in self.app.combo_indiv_baixo.get():
                    self.cursor_rpm.set_alpha(0)
                else:
                    self.cursor_rpm.set_xdata([valor_x_rato])
                    self.cursor_rpm.set_alpha(0.8)

            if getattr(self, 'cursor_delta', None):
                self.cursor_delta.set_xdata([valor_x_rato])
                self.cursor_delta.set_alpha(0.8)

            t_seg_atual = np.interp(valor_x_rato, self.eixo_x_atual, self.tempo_gps_atual)
            
            lon_r = np.interp(t_seg_atual, self.tempo_gps_atual, self.lon_atual)
            lat_r = np.interp(t_seg_atual, self.tempo_gps_atual, self.lat_atual)
            
            if not getattr(self, 'em_sessao_completa', False):
                self.cursor_mapa.set_data([lon_r], [lat_r])
                self.cursor_mapa.set_marker('o')
                self.cursor_mapa.set_color('#f1c40f')
            else:
                self.cursor_mapa.set_data([], [])

            if self.cursor_mapa_ref and len(self.eixo_x_ref) > 0 and not getattr(self, 'em_sessao_completa', False):
                t_seg_ref = np.interp(valor_x_rato, self.eixo_x_ref, self.tempo_gps_ref)
                lon_ref_r = np.interp(t_seg_ref, self.tempo_gps_ref, self.lon_ref)
                lat_ref_r = np.interp(t_seg_ref, self.tempo_gps_ref, self.lat_ref)
                self.cursor_mapa_ref.set_data([lon_ref_r], [lat_ref_r])
                
            self.app.canvas.draw_idle()
        else:
            if self.cursor_vel and self.cursor_vel.get_alpha() != 0:
                self.cursor_vel.set_alpha(0); self.cursor_rpm.set_alpha(0)
                if getattr(self, 'cursor_delta', None): self.cursor_delta.set_alpha(0)
                self.cursor_mapa.set_data([], [])
                if getattr(self, 'cursor_mapa_ref', None): self.cursor_mapa_ref.set_data([], [])
                self.app.canvas.draw_idle()

    def iniciar_parar_simulacao(self):
        t_gps_check = getattr(self, 'tempo_gps_atual', None)
        if t_gps_check is None or len(t_gps_check) == 0 or getattr(self, 'em_sessao_completa', False):
            messagebox.showwarning("Aviso", "A simulação só funciona se tiveres uma Volta Individual selecionada!")
            return

        self.simulacao_ativa = not self.simulacao_ativa
        
        if self.simulacao_ativa:
            self.app.btn_play.configure(text="⏸ PAUSAR SIMULAÇÃO", fg_color="#e74c3c", hover_color="#c0392b")
            if self.idx_animacao >= len(self.tempo_gps_atual) - 1:
                self.idx_animacao = 0 
            self.animar_frame()
        else:
            self.app.btn_play.configure(text="▶ CONTINUAR SIMULAÇÃO", fg_color="#2ecc71", hover_color="#27ae60")

    def animar_frame(self):
        t_gps_check = getattr(self, 'tempo_gps_atual', None)
        if not self.simulacao_ativa or t_gps_check is None or len(t_gps_check) == 0: 
            return
        
        passo = max(1, len(self.tempo_gps_atual) // 500) 
        self.idx_animacao += passo
        
        if self.idx_animacao >= len(self.tempo_gps_atual) - 1:
            self.idx_animacao = len(self.tempo_gps_atual) - 1
            self.simulacao_ativa = False
            self.app.btn_play.configure(text="▶ REINICIAR SIMULAÇÃO", fg_color="#3498db", hover_color="#2980b9")
            
        i = self.idx_animacao
        
        lon_atual = self.lon_atual[i]
        lat_atual = self.lat_atual[i]
        
        if i < len(self.tempo_gps_atual) - passo:
            dx = self.lon_atual[i+passo] - lon_atual
            dy = self.lat_atual[i+passo] - lat_atual
        else:
            dx = lon_atual - self.lon_atual[i-passo]
            dy = lat_atual - self.lat_atual[i-passo]
            
        angulo_rad = math.atan2(dy, dx)
        angulo_graus = math.degrees(angulo_rad)
        
        self.cursor_mapa.set_data([lon_atual], [lat_atual])
        self.cursor_mapa.set_marker((3, 0, angulo_graus - 90)) 
        self.cursor_mapa.set_markersize(18)
        self.cursor_mapa.set_color('#e74c3c')
        
        modo_atual = self.app.modo_analise.get()
        if modo_atual == "Simulação":
            velocidade_inst = self.v_vel_sim[i] if i < len(self.v_vel_sim) else 0
            rpm_inst = self.v_rpm_sim[i] if i < len(self.v_rpm_sim) else 0
            
            self.processador.desenhar_velocimetro(self.app.ax_vel_dial, velocidade_inst, 120.0, "Velocidade Instantânea", "km/h", "#00d4ff")
            self.processador.desenhar_velocimetro(self.app.ax_rpm_dial, rpm_inst, 15000.0, "Rotações do Motor", "RPM", "#ff6b6b")
            
            valor_x_atual = self.eixo_x_atual[i]
            if self.cursor_vel: self.cursor_vel.set_xdata([valor_x_atual]); self.cursor_vel.set_alpha(1.0)
            if self.cursor_rpm: self.cursor_rpm.set_xdata([valor_x_atual]); self.cursor_rpm.set_alpha(1.0)
            if getattr(self, 'cursor_delta', None) and len(self.eixo_x_ref) > 0: 
                self.cursor_delta.set_xdata([valor_x_atual]); self.cursor_delta.set_alpha(1.0)

            tempo_decorrido = self.tempo_gps_atual[i]
            minutos = int(tempo_decorrido // 60)
            segundos = int(tempo_decorrido % 60)
            centesimos = int((tempo_decorrido % 1) * 100)
            
            if getattr(self, 'cronometro_texto', None):
                self.cronometro_texto.set_text(f"{minutos:02d}:{segundos:02d}.{centesimos:02d}")
                
            if getattr(self, 'cursor_mapa_ref', None) and len(self.tempo_gps_ref) > 0:
                lon_ref_inst = np.interp(tempo_decorrido, self.tempo_gps_ref, self.lon_ref)
                lat_ref_inst = np.interp(tempo_decorrido, self.tempo_gps_ref, self.lat_ref)
                
                t_frente = tempo_decorrido + 0.1
                lon_frente = np.interp(t_frente, self.tempo_gps_ref, self.lon_ref)
                lat_frente = np.interp(t_frente, self.tempo_gps_ref, self.lat_ref)
                
                dx_ref = lon_frente - lon_ref_inst
                dy_ref = lat_frente - lat_ref_inst
                
                angulo_rad_ref = math.atan2(dy_ref, dx_ref)
                angulo_graus_ref = math.degrees(angulo_rad_ref)
                
                self.cursor_mapa_ref.set_data([lon_ref_inst], [lat_ref_inst])
                self.cursor_mapa_ref.set_marker((3, 0, angulo_graus_ref - 90))
                self.cursor_mapa_ref.set_markersize(15)
                self.cursor_mapa_ref.set_color('#ffffff')
                self.cursor_mapa_ref.set_markeredgecolor('#00d4ff')
                self.cursor_mapa_ref.set_alpha(0.65)
        else:
            valor_x_atual = self.eixo_x_atual[i]
            if self.cursor_vel: self.cursor_vel.set_xdata([valor_x_atual]); self.cursor_vel.set_alpha(1.0)
            if self.cursor_rpm: self.cursor_rpm.set_xdata([valor_x_atual]); self.cursor_rpm.set_alpha(1.0)
        
        self.app.canvas.draw_idle()
        
        if self.simulacao_ativa:
            self.app.after(30, self.animar_frame)

    def atualizar_ui_historico(self):
        hist = self.gestor_hist.carregar()
        opcoes_historico = [f"{h['piloto']} - {h['pista']}" for h in hist]
        self.app.combo_historico.configure(values=opcoes_historico)

    def carregar_do_historico(self, selecao):
        if selecao in ["Nenhum", "Escolher sessão..."]: return
        hist = self.gestor_hist.carregar()
        caminho = next((h['caminho'] for h in hist if f"{h['piloto']} - {h['pista']}" == selecao), None)
        if caminho:
            if os.path.exists(caminho): 
                self.app.combo_historico.configure(command=None)
                self.processar_ficheiro_xrk(caminho)
                self.app.combo_historico.set(selecao)
                self.app.combo_historico.configure(command=self.carregar_do_historico)
            else:
                messagebox.showwarning("Erro", "Ficheiro apagado.")
                self.gestor_hist.remover(caminho)
                self.app.combo_historico.configure(command=None)
                self.atualizar_ui_historico()
                self.app.combo_historico.set("Escolher sessão...")
                self.app.combo_historico.configure(command=self.carregar_do_historico)
            
    def abrir_ficheiro(self):
        caminho = filedialog.askopenfilename(title="Selecionar Ficheiro", filetypes=[("XRK", "*.xrk"), ("All", "*.*")])
        if caminho: self.processar_ficheiro_xrk(caminho)
        
    def processar_ficheiro_xrk(self, caminho):
        if self.motor.abrir_ficheiro(caminho):
            info = self.motor.obter_info_sessao()
            self.app.atualizar_textos(info['piloto'], info['pista'])
            self.gestor_hist.adicionar(caminho, info['piloto'], info['pista'])
            
            self.app.combo_historico.configure(command=None)
            self.atualizar_ui_historico()
            self.app.combo_historico.set(f"{info['piloto']} - {info['pista']}")
            self.app.combo_historico.configure(command=self.carregar_do_historico)
            
            voltasBrutas = self.motor.obter_voltas()
            if len(voltasBrutas) > 2: 
                self.voltas = voltasBrutas[1:-1]
            else:
                self.voltas = voltasBrutas
            
            self.opcoes_voltas_str = ["Sessão Completa"] + [
                f"Volta {i} ({v['duracao']:.2f}s)" for i, v in enumerate(self.voltas, start=1)
            ]
            self.app.combo_voltas_ref.configure(values=[f"Volta {i}" for i in range(1, len(self.voltas) + 1)])
            self.app.atualizar_opcoes_voltas(self.opcoes_voltas_str)
            
            if len(self.voltas) > 3:
                self.voltas_incluidas = [False, False] + [True] * (len(self.voltas) - 2)
            else:
                self.voltas_incluidas = [True] * len(self.voltas)
                
            ativas = sum(self.voltas_incluidas)
            self.btn_filtro_voltas.configure(text=f"Voltas: {ativas}/{len(self.voltas)} Ativas ▼")

            # CORREÇÃO: Remover a opção "Aceleração vs Travagem" dos dropdowns de resumo do ecrã
            opcoes_resumo_limpas = ["Evolução dos Tempos", "Pódio da Sessão (Top 3)", "Desconstrução de Setores"]
            self.app.combo_resumo_cima.configure(values=opcoes_resumo_limpas)
            self.app.combo_resumo_baixo.configure(values=opcoes_resumo_limpas)
            
            # Forçar uma seleção padrão válida caso estivesse no módulo removido
            if self.app.combo_resumo_cima.get() == "Aceleração vs Travagem":
                self.app.combo_resumo_cima.set("Evolução dos Tempos")
            if self.app.combo_resumo_baixo.get() == "Aceleração vs Travagem":
                self.app.combo_resumo_baixo.set("Pódio da Sessão (Top 3)")

            self.id_accel, self.id_lat, self.id_lon, self.id_vel, self.id_rpm, self.id_water, self.id_exhaust = self.motor.encontrar_sensores()
            voltas_data = []
            for v in self.voltas:
                t_g, v_lt = self.motor.obter_dados(self.id_lat, v['id'] - 1, is_gps=True)
                _, v_ln = self.motor.obter_dados(self.id_lon, v['id'] - 1, is_gps=True)
                if t_g and v_lt and v_ln:
                    voltas_data.append({'t_gps': t_g, 'lon': v_ln, 'lat': v_lt})
            self.frac_33, self.frac_66 = self.processador.obter_limites_setores(voltas_data)
            self.mudar_volta("Sessão Completa")
        else: 
            messagebox.showerror("Erro", "Falha no ficheiro.")

if __name__ == "__main__":
    app_controller = AppControlador()
    app_controller.iniciar()