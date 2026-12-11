# Officina Motori per Steam Deck: piccolo server locale (solo 127.0.0.1) che serve il gioco
# e salva le opzioni che servono al lanciatore (limite degli FPS, motore grafico) in opzioni.txt
import functools, http.server, json, os, sys

gioco, opzioni, porta = sys.argv[1], sys.argv[2], int(sys.argv[3])
PROVA = os.path.join(os.path.dirname(os.path.abspath(opzioni)), 'vulkan_in_prova')
VALIDI = {'fps': ('30', '60', 'auto', 'max'), 'gpu': ('gl', 'vulkan')}


def leggi():
    o = {'fps': 'auto', 'gpu': 'gl'}
    try:
        for riga in open(opzioni):
            k, _, v = riga.strip().partition('=')
            if k in VALIDI and v in VALIDI[k]:
                o[k] = v
    except OSError:
        pass
    return o


class Gestore(http.server.SimpleHTTPRequestHandler):
    def do_POST(self):
        if self.path != '/opzioni':
            self.send_error(404)
            return
        try:
            n = min(int(self.headers.get('Content-Length') or 0), 4096)
            dati = json.loads(self.rfile.read(n) or b'{}')
            o = leggi()
            for k, ammessi in VALIDI.items():
                v = str(dati.get(k, o[k]))
                if v in ammessi:
                    o[k] = v
            with open(opzioni, 'w') as f:
                for k in VALIDI:
                    f.write(k + '=' + o[k] + '\n')
            # il gioco ha disegnato davvero: il motore grafico scelto funziona
            if dati.get('gpuok') and os.path.exists(PROVA):
                os.remove(PROVA)
            self.send_response(204)
            self.end_headers()
        except Exception:
            self.send_error(400)

    def end_headers(self):
        # niente cache nel browser: dopo un aggiornamento il gioco nuovo si vede subito
        self.send_header('Cache-Control', 'no-cache, no-store, must-revalidate')
        super().end_headers()

    def log_message(self, *a):
        pass


http.server.ThreadingHTTPServer(('127.0.0.1', porta), functools.partial(Gestore, directory=gioco)).serve_forever()
