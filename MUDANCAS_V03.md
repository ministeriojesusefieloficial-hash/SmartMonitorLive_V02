# V0.3
**Feito:** modo "Instr. + Vozes" (padrão em cenas novas) com dois faders por retorno no PC (`mixer.py`, `server.py`, `engine.py`); campos `vol_a`/`vol_b` salvos nas cenas; teste novo; `.github/workflows/build.yml`.
**Usar:** instrumentos (AUX 1) na entrada 1, vozes (AUX 2) na entrada 2, opção "Mono" desmarcada. Cenas antigas mantêm a fonte salva: troque para "Instr. + Vozes".
**Não testado:** Windows, ASIO, Q24, interface gráfica, build do EXE/APK, celulares.
**Proposto:** faders no celular, login com senha, temas dia/noite, tela desligada, Oboe, pacotes de 5 ms.

## V0.3.1
Fader master sempre visível. Faders 1/2 só com entrada de 2 canais e "Separar canais 1/2" marcado; entrada de 1 canal usa mono automaticamente. Interface não testada no Windows.

## V0.4
Faders Instrumentos e Vozes no receptor HTML (só com 2 entradas separadas), sincronizados com o PC. O APK ainda não tem esses faders. Não testado em celular nem na tela do Windows.

## V0.5
Pareamento persistente por retorno e botão Desparear; reconexão automática no navegador; filas maiores (menos cortes, pode somar atraso); APK salva IP/PIN, conecta ao abrir, buffer inicial 40 ms, Wi-Fi de baixa latência. Sem teste em aparelhos. Pendente: faders no APK, login com senha, layout estreito.
