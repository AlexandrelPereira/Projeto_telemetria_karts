import json 
import os 

class GestorHistorico: 
    def __init__(self, ficheiro="historico_sessoes.json"):
        self.ficheiro = ficheiro

    def carregar(self):
        if os.path.exists(self.ficheiro):
            try:
                with open(self.ficheiro, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except:
                return []
        return []
    
    def adicionar(self, caminho, piloto, pista):
        hist = self.carregar()

        hist = [h for h in hist if h['caminho'] != caminho]

        hist.insert(0, {'caminho': caminho, 'piloto': piloto, 'pista': pista})

        hist = hist[:10] # Guardar apenas os 10 mais recentes

        with open(self.ficheiro, 'w', encoding='utf-8') as f:
            json.dump(hist, f, ensure_ascii=False, indent=4)
