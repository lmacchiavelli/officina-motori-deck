# Officina Motori per Steam Deck: aggiornamento automatico da GitHub.
# Il lanciatore lo esegue a ogni avvio. Se c'e internet e su GitHub c'e una versione nuova,
# scarica il pacchetto e sostituisce i file del gioco. Senza internet non fa niente e il gioco
# parte con la versione che c'e gia. Il garage non si tocca: e salvato nel browser.
import io, os, shutil, sys, time, urllib.request, zipfile

REPO = 'lmacchiavelli/officina-motori-deck'
URL_VER = 'https://raw.githubusercontent.com/' + REPO + '/main/versione.txt'
URL_ZIP = 'https://codeload.github.com/' + REPO + '/zip/refs/heads/main'
# file della cartella principale che arrivano da GitHub (il resto, come opzioni.txt e avvio.log, resta)
FILE_RADICE = ('Officina Motori.sh', 'server.py', 'aggiorna.py', 'LEGGIMI.txt', 'icona.png')

dir_gioco = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))


def log(m):
    print('aggiornamento: ' + m, flush=True)


def scarica(url, attesa):
    req = urllib.request.Request(url + ('&' if '?' in url else '?') + 't=' + str(int(time.time())),
                                 headers={'User-Agent': 'OfficinaMotori-SteamDeck', 'Cache-Control': 'no-cache'})
    with urllib.request.urlopen(req, timeout=attesa) as r:
        return r.read()


def main():
    try:
        locale = open(os.path.join(dir_gioco, 'versione.txt')).read().strip()
    except Exception:
        locale = ''
    try:
        remota = scarica(URL_VER, 5).decode('utf-8', 'replace').strip()
    except Exception as e:
        log('niente internet o GitHub non risponde, parto con la versione ' + (locale or 'installata') + ' (' + type(e).__name__ + ')')
        return
    if not remota or remota == locale:
        log('gioco gia aggiornato (' + (locale or '?') + ')')
        return
    log('nuova versione ' + remota + ' (prima ' + (locale or 'nessuna') + '), scarico')
    try:
        dati = scarica(URL_ZIP, 90)
        z = zipfile.ZipFile(io.BytesIO(dati))
    except Exception as e:
        log('download non riuscito, parto con la versione di prima (' + type(e).__name__ + ')')
        return
    nomi = z.namelist()
    radice = nomi[0].split('/')[0] + '/'
    if radice + 'gioco/index.html' not in nomi:
        log('pacchetto incompleto, non aggiorno')
        return
    tmp = os.path.join(dir_gioco, '.aggiornamento')
    shutil.rmtree(tmp, ignore_errors=True)
    os.makedirs(tmp)
    for n in nomi:
        if n.endswith('/') or not n.startswith(radice):
            continue
        rel = n[len(radice):]
        if rel.startswith('/') or '..' in rel.split('/'):
            continue
        dest = os.path.join(tmp, rel)
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        with open(dest, 'wb') as f:
            f.write(z.read(n))
    # cartella del gioco: la nuova prende il posto della vecchia
    vecchio = os.path.join(dir_gioco, 'gioco.vecchio')
    shutil.rmtree(vecchio, ignore_errors=True)
    if os.path.isdir(os.path.join(dir_gioco, 'gioco')):
        os.replace(os.path.join(dir_gioco, 'gioco'), vecchio)
    os.replace(os.path.join(tmp, 'gioco'), os.path.join(dir_gioco, 'gioco'))
    shutil.rmtree(vecchio, ignore_errors=True)
    # lanciatore e file accanto: rinominati sopra i vecchi (lo script che sta girando non si rompe)
    for nome in FILE_RADICE:
        p = os.path.join(tmp, nome)
        if os.path.isfile(p):
            if nome.endswith('.sh'):
                os.chmod(p, 0o755)
            os.replace(p, os.path.join(dir_gioco, nome))
    with open(os.path.join(dir_gioco, 'versione.txt'), 'w') as f:
        f.write(remota + '\n')
    shutil.rmtree(tmp, ignore_errors=True)
    log('aggiornato alla versione ' + remota)


if __name__ == '__main__':
    try:
        main()
    except Exception as e:
        log('errore, parto con la versione di prima (' + type(e).__name__ + ': ' + str(e)[:200] + ')')
