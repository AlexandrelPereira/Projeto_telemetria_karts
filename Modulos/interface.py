import customtkinter as ctk
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.gridspec as gridspec
import matplotlib.patches as patches

ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

# ── Paleta Racing ────────────────────────────────────────────
BG_DEEP    = "#0a0a0f"
BG_PANEL   = "#111118"
BG_CARD    = "#1a1a24"
BORDER     = "#2a2a38"
ACCENT     = "#f1c40f"
ACCENT2    = "#00d4ff"
TEXT_PRI   = "#f0f0f0"
TEXT_SEC   = "#7a7a9a"
S1_COLOR   = "#00a8ff"
S2_COLOR   = "#9c88ff"
S3_COLOR   = "#f1c40f"
# ─────────────────────────────────────────────────────────────

class JanelaPrincipal(ctk.CTk):
    def __init__(self, comando_abrir_ficheiro, comando_mudar_volta,
                 comando_mudar_vista, comando_mudar_modo,
                 comando_carregar_historico, comando_mudar_grafico_resumo,
                 comando_play_simulacao, comando_mudar_eixo_x):
        super().__init__()

        self.title("EKO TEAM PRO · Telemetria")
        self.geometry("1280x720")
        self.minsize(1000, 600)
        self.configure(fg_color=BG_DEEP)

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self._build_sidebar(
            comando_abrir_ficheiro, comando_mudar_volta,
            comando_mudar_vista, comando_mudar_modo,
            comando_carregar_historico, comando_mudar_grafico_resumo,
            comando_play_simulacao
        )
        self._build_main_area(comando_mudar_vista, comando_mudar_grafico_resumo, comando_mudar_eixo_x)
        self._build_stats_bar()

        self.preparar_layout("Individual", "Abre um ficheiro .xrk para começar")

    def _build_sidebar(self, cmd_abrir, cmd_volta, cmd_vista,
                       cmd_modo, cmd_hist, cmd_resumo, cmd_play):
        sb = ctk.CTkFrame(self, width=220, corner_radius=0, fg_color=BG_PANEL, border_width=0)
        sb.grid(row=0, column=0, sticky="nsew")
        sb.grid_propagate(False)
        self.frame_lateral = sb

        logo_frame = ctk.CTkFrame(sb, fg_color=BG_CARD, corner_radius=0)
        logo_frame.pack(fill="x")

        ctk.CTkLabel(logo_frame, text="EKO TEAM", font=ctk.CTkFont("Helvetica", 22, weight="bold"), text_color=ACCENT).pack(pady=(18, 2))
        ctk.CTkLabel(logo_frame, text="TELEMETRIA PRO", font=ctk.CTkFont("Helvetica", 9), text_color=TEXT_SEC).pack(pady=(0, 14))

        ctk.CTkFrame(sb, height=2, fg_color=ACCENT, corner_radius=0).pack(fill="x")

        btn_frame = ctk.CTkFrame(sb, fg_color="transparent")
        btn_frame.pack(fill="x", padx=16, pady=(16, 8))

        self.btn_abrir = ctk.CTkButton(
            btn_frame, text="▲   CARREGAR SESSÃO", command=cmd_abrir, height=36,
            font=ctk.CTkFont("Helvetica", 11, weight="bold"), fg_color=ACCENT, hover_color="#d4ac0d", text_color="#000000", corner_radius=4
        )
        self.btn_abrir.pack(fill="x")

        self._section_label(sb, "SESSÕES RECENTES")
        self.combo_historico = self._make_dropdown(sb, ["Escolher sessão..."], cmd_hist)

        info_card = ctk.CTkFrame(sb, fg_color=BG_CARD, corner_radius=6)
        info_card.pack(fill="x", padx=12, pady=(4, 0))

        self.lbl_piloto = ctk.CTkLabel(info_card, text="Piloto: —", font=ctk.CTkFont("Helvetica", 12), text_color=TEXT_PRI, anchor="w")
        self.lbl_piloto.pack(fill="x", padx=12, pady=(10, 2))
        self.lbl_pista = ctk.CTkLabel(info_card, text="Pista: —", font=ctk.CTkFont("Helvetica", 12), text_color=TEXT_SEC, anchor="w")
        self.lbl_pista.pack(fill="x", padx=12, pady=(0, 10))

        self._section_label(sb, "MODO")
        self.modo_analise = ctk.CTkSegmentedButton(
            sb, values=["Individual", "Comparação", "Simulação"], command=cmd_modo,
            font=ctk.CTkFont("Helvetica", 11), fg_color=BG_CARD, selected_color=ACCENT,
            selected_hover_color="#d4ac0d", unselected_color=BG_CARD, unselected_hover_color=BORDER, text_color=TEXT_PRI, text_color_disabled=TEXT_SEC
        )
        self.modo_analise.pack(fill="x", padx=12, pady=(0, 4))
        self.modo_analise.set("Individual")

        self._section_label(sb, "VOLTA")
        self.combo_voltas = self._make_dropdown(sb, ["Sessão Completa"], cmd_volta)

        # ── Referência Clássica ─────────────────────────────────
        self.lbl_seletor_ref = self._section_label(sb, "REFERÊNCIA", show=False)
        self.combo_voltas_ref = self._make_dropdown(sb, ["Nenhuma"], cmd_volta, show=False)

        self.frame_simulacao = ctk.CTkFrame(sb, fg_color="transparent")
        self.btn_play = ctk.CTkButton(
            self.frame_simulacao, text="▶   INICIAR SIMULAÇÃO", command=cmd_play, height=36,
            font=ctk.CTkFont("Helvetica", 11, weight="bold"), fg_color="#27ae60", hover_color="#1e8449", text_color=TEXT_PRI, corner_radius=4
        )
        self.btn_play.pack(fill="x", padx=12, pady=8)

        sb.grid_rowconfigure(20, weight=1)

        footer = ctk.CTkFrame(sb, fg_color=BG_CARD, corner_radius=0)
        footer.pack(fill="x", side="bottom")
        ctk.CTkLabel(footer, text="EKO TEAM © 2025", font=ctk.CTkFont("Helvetica", 9), text_color=TEXT_SEC).pack(pady=8)

    def _section_label(self, parent, text, show=True):
        lbl = ctk.CTkLabel(parent, text=text, font=ctk.CTkFont("Helvetica", 9, weight="bold"), text_color=TEXT_SEC, anchor="w")
        if show: lbl.pack(fill="x", padx=16, pady=(12, 2))
        return lbl

    def _make_dropdown(self, parent, values, cmd, show=True):
        dd = ctk.CTkOptionMenu(
            parent, values=values, command=cmd, font=ctk.CTkFont("Helvetica", 11),
            fg_color=BG_CARD, button_color=BORDER, button_hover_color=ACCENT, dropdown_fg_color=BG_CARD, dropdown_hover_color=BORDER, text_color=TEXT_PRI, corner_radius=4, height=32
        )
        if show: dd.pack(fill="x", padx=12, pady=(0, 4))
        return dd

    def _build_main_area(self, cmd_vista, cmd_resumo, cmd_eixo_x):
        main = ctk.CTkFrame(self, corner_radius=0, fg_color=BG_DEEP)
        main.grid(row=0, column=1, sticky="nsew", padx=(1, 0))
        main.grid_rowconfigure(1, weight=1)
        main.grid_columnconfigure(0, weight=1)
        self.frame_graficos = main

        topbar = ctk.CTkFrame(main, fg_color=BG_PANEL, corner_radius=0, height=48)
        topbar.grid(row=0, column=0, sticky="ew")
        topbar.grid_propagate(False)

        self.seletor_vista = ctk.CTkOptionMenu(
            topbar, values=["Trajetória", "Travagem", "Setores"], command=cmd_vista, width=200, height=32,
            font=ctk.CTkFont("Helvetica", 12), fg_color=BG_CARD, button_color=ACCENT, button_hover_color="#d4ac0d", dropdown_fg_color=BG_CARD, text_color=TEXT_PRI, corner_radius=4, dynamic_resizing=False
        )
        self.seletor_vista.pack(side="left", padx=16, pady=8)
        self.seletor_vista.set("Trajetória")

        self.seletor_eixo_x = ctk.CTkSegmentedButton(
            topbar, values=["Tempo", "Distância"],
            command=cmd_eixo_x,
            font=ctk.CTkFont("Helvetica", 11, weight="bold"),
            fg_color=BG_CARD, selected_color=BORDER,
            selected_hover_color="#3a3a48",
            unselected_color=BG_CARD,
            unselected_hover_color=BORDER,
            text_color=TEXT_SEC
        )
        self.seletor_eixo_x.pack(side="left", padx=0, pady=8)
        self.seletor_eixo_x.set("Distância") 

        # ── Switch para ligar/desligar as Setas de Direção ──
        self.switch_vetores = ctk.CTkSwitch(
            topbar, text="Setas de Direção", command=cmd_vista,
            font=ctk.CTkFont("Helvetica", 11, weight="bold"),
            text_color=TEXT_SEC, progress_color=ACCENT
        )
        self.switch_vetores.pack(side="left", padx=16, pady=8)
        self.switch_vetores.select() 

        opcoes_modulos = ["Evolução dos Tempos", "Pódio da Sessão (Top 3)", "Desconstrução de Setores", "Aceleração vs Travagem"]
        opcoes_indiv   = ["Gráfico de Velocidade", "Gráfico de RPM", "Diagrama G-G", "Informações de Kart"]

        def _make_top_dropdown(values, default):
            dd = ctk.CTkOptionMenu(
                topbar, values=values, command=cmd_resumo, width=200, height=32,
                font=ctk.CTkFont("Helvetica", 11), fg_color=BG_CARD, button_color=BORDER, button_hover_color=ACCENT, dropdown_fg_color=BG_CARD, text_color=TEXT_PRI, corner_radius=4
            )
            dd.set(default)
            return dd

        self.combo_resumo_cima  = _make_top_dropdown(opcoes_modulos, "Evolução dos Tempos")
        self.combo_resumo_baixo = _make_top_dropdown(opcoes_modulos, "Pódio da Sessão (Top 3)")
        self.combo_indiv_cima   = _make_top_dropdown(opcoes_indiv,   "Gráfico de Velocidade")
        self.combo_indiv_baixo  = _make_top_dropdown(opcoes_indiv,   "Gráfico de RPM")

        canvas_frame = ctk.CTkFrame(main, fg_color=BG_DEEP, corner_radius=0)
        canvas_frame.grid(row=1, column=0, sticky="nsew")

        self.figura = Figure(figsize=(10, 5), dpi=100)
        self.figura.patch.set_facecolor(BG_DEEP)

        self.ax_pista = self.ax_grafico = self.ax_grafico_rpm = None
        self.ax_grafico_delta = self.ax_pista_ref = None

        self.canvas = FigureCanvasTkAgg(self.figura, master=canvas_frame)
        self.canvas.get_tk_widget().pack(fill="both", expand=True)

    def _build_stats_bar(self):
        # 1. Contentor Principal de Tempos e Velocidades
        self.bar_container = ctk.CTkFrame(self.frame_graficos, fg_color=BG_PANEL, corner_radius=0, height=72)
        self.bar_container.grid(row=2, column=0, sticky="ew")
        self.bar_container.grid_propagate(False)
        self.bar_container.grid_columnconfigure((0, 1), weight=1, uniform="stats_bar")

        ctk.CTkFrame(self.bar_container, height=2, fg_color=BORDER, corner_radius=0).grid(row=0, column=0, columnspan=2, sticky="ew")

        # Painel da Volta Atual
        self.bar_atual = ctk.CTkFrame(self.bar_container, fg_color="transparent")
        self.bar_atual.grid(row=1, column=0, columnspan=2, sticky="nsew", pady=8)
        self.bar_atual.grid_columnconfigure((0, 1, 2), weight=1)

        # Painel da Volta de Referência
        self.bar_ref = ctk.CTkFrame(self.bar_container, fg_color="transparent")
        self.bar_ref.grid_columnconfigure((0, 1, 2), weight=1)

        def create_stat_cells(parent, prefix_titulo=""):
            f1 = ctk.CTkFrame(parent, fg_color="transparent")
            f1.grid(row=0, column=0, sticky="nsew")
            ctk.CTkLabel(f1, text=f"{prefix_titulo}TEMPO DA VOLTA", font=ctk.CTkFont("Helvetica", 9), text_color=TEXT_SEC).pack()
            lbl_tempo = ctk.CTkLabel(f1, text="—", font=ctk.CTkFont("Helvetica", 18, weight="bold"), text_color=TEXT_PRI)
            lbl_tempo.pack()

            f2 = ctk.CTkFrame(parent, fg_color="transparent")
            f2.grid(row=0, column=1, sticky="nsew")
            ctk.CTkLabel(f2, text=f"{prefix_titulo}V. MÁXIMA", font=ctk.CTkFont("Helvetica", 9), text_color=TEXT_SEC).pack()
            lbl_vmax = ctk.CTkLabel(f2, text="—", font=ctk.CTkFont("Helvetica", 18, weight="bold"), text_color="#2ecc71")
            lbl_vmax.pack()

            f3 = ctk.CTkFrame(parent, fg_color="transparent")
            f3.grid(row=0, column=2, sticky="nsew")
            ctk.CTkLabel(f3, text=f"{prefix_titulo}V. MÍNIMA", font=ctk.CTkFont("Helvetica", 9), text_color=TEXT_SEC).pack()
            lbl_vmin = ctk.CTkLabel(f3, text="—", font=ctk.CTkFont("Helvetica", 18, weight="bold"), text_color="#e74c3c")
            lbl_vmin.pack()
            return lbl_tempo, lbl_vmax, lbl_vmin

        self.lbl_stat_tempo, self.lbl_stat_vmax, self.lbl_stat_vmin = create_stat_cells(self.bar_atual)
        self.lbl_stat_tempo_ref, self.lbl_stat_vmax_ref, self.lbl_stat_vmin_ref = create_stat_cells(self.bar_ref, "REF · ")

        # 2. Contentor Principal de Setores
        self.sec_container = ctk.CTkFrame(self.frame_graficos, fg_color=BG_CARD, corner_radius=0, height=36)
        self.sec_container.grid(row=3, column=0, sticky="ew")
        self.sec_container.grid_propagate(False)
        self.sec_container.grid_columnconfigure((0, 1), weight=1, uniform="sec_bar")

        self.sec_atual = ctk.CTkFrame(self.sec_container, fg_color="transparent")
        self.sec_atual.grid(row=0, column=0, columnspan=2, sticky="nsew")
        self.sec_atual.grid_columnconfigure((0, 1, 2), weight=1)

        self.sec_ref = ctk.CTkFrame(self.sec_container, fg_color="transparent")
        self.sec_ref.grid_columnconfigure((0, 1, 2), weight=1)

        def create_sector_cells(parent):
            lbl1 = ctk.CTkLabel(parent, text="S1   —", font=ctk.CTkFont("Helvetica", 12, weight="bold"), text_color=S1_COLOR)
            lbl1.grid(row=0, column=0, sticky="nsew", pady=8)
            lbl2 = ctk.CTkLabel(parent, text="S2   —", font=ctk.CTkFont("Helvetica", 12, weight="bold"), text_color=S2_COLOR)
            lbl2.grid(row=0, column=1, sticky="nsew", pady=8)
            lbl3 = ctk.CTkLabel(parent, text="S3   —", font=ctk.CTkFont("Helvetica", 12, weight="bold"), text_color=S3_COLOR)
            lbl3.grid(row=0, column=2, sticky="nsew", pady=8)
            return lbl1, lbl2, lbl3

        self.lbl_s1, self.lbl_s2, self.lbl_s3 = create_sector_cells(self.sec_atual)
        self.lbl_s1_ref, self.lbl_s2_ref, self.lbl_s3_ref = create_sector_cells(self.sec_ref)

        self.frame_setores = self.sec_container
        self.frame_stats = ctk.CTkFrame(self.frame_graficos, fg_color="transparent")

        self.stats_sep = ctk.CTkFrame(self.bar_container, width=1, fg_color=BORDER, corner_radius=0)
        self.sec_sep = ctk.CTkFrame(self.sec_container, width=1, fg_color=BORDER, corner_radius=0)

    # ── MÉTODOS DA CLASSE CORRETAMENTE IDENTADOS AO NÍVEL DA CLASSE (4 ESPAÇOS) ──
    def alternar_elementos_interface(self, sessao_completa):
        modo = self.modo_analise.get()

        if sessao_completa:
            self.seletor_vista.pack_forget()
            self.seletor_eixo_x.pack_forget()
            if hasattr(self, 'switch_vetores'): self.switch_vetores.pack_forget()
            self.combo_indiv_cima.pack_forget()
            self.combo_indiv_baixo.pack_forget()
            self.combo_resumo_cima.pack(side="right", padx=(4, 16), pady=8)
            self.combo_resumo_baixo.pack(side="right", padx=4, pady=8)
        else:
            self.combo_resumo_cima.pack_forget()
            self.combo_resumo_baixo.pack_forget()
            self.seletor_vista.pack(side="left", padx=16, pady=8)
            self.seletor_eixo_x.pack(side="left", padx=0, pady=8)
            if hasattr(self, 'switch_vetores'): self.switch_vetores.pack(side="left", padx=16, pady=8)
            
            if modo == "Simulação":
                self.combo_indiv_cima.pack_forget()
                self.combo_indiv_baixo.pack_forget()
            else:
                self.combo_indiv_cima.pack(side="right", padx=(4, 16), pady=8)
                self.combo_indiv_baixo.pack(side="right", padx=4, pady=8)

        # MÁGICA DO LAYOUT: Ativa as divisões verticais apenas no modo de Comparação
        if modo == "Comparação" and not sessao_completa:
            self.bar_atual.grid(row=1, column=0, columnspan=1, sticky="nsew", pady=8)
            self.bar_ref.grid(row=1, column=1, columnspan=1, sticky="nsew", pady=8)
            if hasattr(self, 'stats_sep'): self.stats_sep.grid(row=1, column=0, columnspan=2, sticky="ns", pady=4)

            self.sec_atual.grid(row=0, column=0, columnspan=1, sticky="nsew")
            self.sec_ref.grid(row=0, column=1, columnspan=1, sticky="nsew")
            if hasattr(self, 'sec_sep'): self.sec_sep.grid(row=0, column=0, columnspan=2, sticky="ns", pady=2)
        else:
            self.bar_atual.grid(row=1, column=0, columnspan=2, sticky="nsew", pady=8)
            self.bar_ref.grid_forget()
            if hasattr(self, 'stats_sep'): self.stats_sep.grid_forget()

            self.sec_atual.grid(row=0, column=0, columnspan=2, sticky="nsew")
            self.sec_ref.grid_forget()
            if hasattr(self, 'sec_sep'): self.sec_sep.grid_forget()

    def atualizar_stats(self, tempo, vmax, vmin, tempo_ref=None, vmax_ref=None, vmin_ref=None):
        self.lbl_stat_tempo.configure(text=tempo)
        self.lbl_stat_vmax.configure(text=vmax)
        self.lbl_stat_vmin.configure(text=vmin)
        if tempo_ref: self.lbl_stat_tempo_ref.configure(text=tempo_ref)
        if vmax_ref: self.lbl_stat_vmax_ref.configure(text=vmax_ref)
        if vmin_ref: self.lbl_stat_vmin_ref.configure(text=vmin_ref)

    def atualizar_setores(self, s1, s2, s3, s1_ref=None, s2_ref=None, s3_ref=None):
        self.lbl_s1.configure(text=f"S1   {s1}")
        self.lbl_s2.configure(text=f"S2   {s2}")
        self.lbl_s3.configure(text=f"S3   {s3}")
        if s1_ref: self.lbl_s1_ref.configure(text=f"S1   {s1_ref}")
        if s2_ref: self.lbl_s2_ref.configure(text=f"S2   {s2_ref}")
        if s3_ref: self.lbl_s3_ref.configure(text=f"S3   {s3_ref}")

    def atualizar_textos(self, piloto, pista):
        self.lbl_piloto.configure(text=f"Piloto: {piloto}")
        self.lbl_pista.configure(text=f"Pista: {pista}")

    def atualizar_opcoes_voltas(self, lista_opcoes):
        self.combo_voltas.configure(values=lista_opcoes)
        self.combo_voltas.set(lista_opcoes[0])
        
        opcoes_ref = ["Nenhuma"] + [o for o in lista_opcoes if "Sessão Completa" not in o]
        if hasattr(self, 'combo_voltas_ref'):
            self.combo_voltas_ref.configure(values=opcoes_ref)
            self.combo_voltas_ref.set("Nenhuma")

    def atualizar_historico(self, lista_nomes):
        if lista_nomes:
            self.combo_historico.configure(values=lista_nomes)
            self.combo_historico.set(lista_nomes[0])
        else:
            self.combo_historico.configure(values=["Nenhum"])
            self.combo_historico.set("Nenhum")

    def preparar_layout(self, modo, mensagem=""):
        self.figura.clear()

        # Inicializar todos os eixos como None para evitar conflitos entre modos
        self.ax_pista = self.ax_grafico = self.ax_grafico_rpm = None
        self.ax_grafico_delta = self.ax_pista_ref = None
        self.ax_vel_dial = self.ax_rpm_dial = None  # Novos eixos para os velocímetros na Simulação

        if modo == "Individual":
            gs = gridspec.GridSpec(2, 2, figure=self.figura, left=0.06, right=0.94, top=0.93, bottom=0.08, hspace=0.45, wspace=0.25)
            self.ax_pista        = self.figura.add_subplot(gs[:, 0])
            self.ax_grafico      = self.figura.add_subplot(gs[0, 1])
            self.ax_grafico_rpm  = self.figura.add_subplot(gs[1, 1])

        elif modo == "Simulação":
            # GRELHA ULTRA-COMPACTA: 3 Linhas por 4 Colunas para encaixar tudo perfeitamente
            gs = gridspec.GridSpec(3, 4, figure=self.figura, left=0.06, right=0.94, top=0.93, bottom=0.06, hspace=0.55, wspace=0.35)
            
            # Lado Esquerdo: Pista ocupa as primeiras duas linhas, Manómetros ficam na base
            self.ax_pista        = self.figura.add_subplot(gs[0:2, 0:2])
            self.ax_vel_dial     = self.figura.add_subplot(gs[2, 0])
            self.ax_rpm_dial     = self.figura.add_subplot(gs[2, 1])
            
            # Lado Direito: Os mesmos 3 gráficos empilhados da Comparação
            self.ax_grafico      = self.figura.add_subplot(gs[0, 2:4])
            self.ax_grafico_rpm  = self.figura.add_subplot(gs[1, 2:4])
            self.ax_grafico_delta = self.figura.add_subplot(gs[2, 2:4])

        elif modo == "Comparação":
            gs = gridspec.GridSpec(3, 2, figure=self.figura, left=0.06, right=0.94, top=0.93, bottom=0.06, 
                                   hspace=0.55, wspace=0.28, height_ratios=[2.2, 0.8, 0.6])
            
            vista = self.seletor_vista.get()
            
            if vista == "Trajetória":
                self.ax_pista        = self.figura.add_subplot(gs[0, :]) 
                self.ax_pista_ref    = None
                y_inicio, y_fim = 0.21, 0.43
            else:
                self.ax_pista        = self.figura.add_subplot(gs[0, 0]) 
                self.ax_pista_ref    = self.figura.add_subplot(gs[0, 1]) 
                y_inicio, y_fim = 0.21, 0.95
            
            self.ax_grafico      = self.figura.add_subplot(gs[1, 0])
            self.ax_grafico_rpm  = self.figura.add_subplot(gs[1, 1])
            self.ax_grafico_delta = self.figura.add_subplot(gs[2, :])

            from matplotlib.lines import Line2D
            linha_divisao = Line2D([0.50, 0.50], [y_inicio, y_fim], color=BORDER, linewidth=1.5, linestyle='--', alpha=0.4)
            self.figura.add_artist(linha_divisao)

        eixos = [self.ax_pista, self.ax_grafico, self.ax_grafico_rpm, self.ax_pista_ref, self.ax_grafico_delta, self.ax_vel_dial, self.ax_rpm_dial]
            
        for ax in eixos:
            if ax is None: continue
            ax.set_facecolor(BG_CARD)
            
            eh_pista_ou_dial = ax in (self.ax_pista, self.ax_pista_ref, self.ax_vel_dial, self.ax_rpm_dial)
            if not eh_pista_ou_dial:
                ax.tick_params(colors=TEXT_SEC, labelsize=8)
                for spine in ax.spines.values(): spine.set_color(BORDER)
                ax.spines["top"].set_visible(False)
                ax.spines["right"].set_visible(False)
            else:
                ax.axis("off")

        if mensagem and getattr(self, 'ax_pista', None):
            self.ax_pista.text(0.5, 0.5, mensagem, color=TEXT_SEC, ha="center", va="center", fontsize=11)

        self.canvas.draw()

    