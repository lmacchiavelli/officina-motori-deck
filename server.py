# Officina Motori per Steam Deck: piccolo server locale (solo 127.0.0.1) che serve il gioco
# e salva le opzioni che servono al lanciatore (per ora il limite degli FPS) in opzioni.txt
import functools, http.server, json, sys

gioco, opzioni, porta = sys.argv[1], sys.argv[2], int(sys.argv[3])
VALORI = ('30', '60', 'auto', 'max')


class Gestore(http.server.SimpleHTTPRequestHandler):
    def do_POST(self):
        if self.path != '/opzioni':
            self.send_error(404)
            return
        try:
            n = min(int(self.headers.get('Content-Length') or 0), 4096)
            dati = json.loads(self.rfile.read(n) or b'{}')
            fps = str(dati.get('fps', 'auto'))
            if fps not in VALORI:
                fps = 'auto'
            with open(opzioni, 'w') as f:
                f.write('fps=' + fps + '\n')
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
