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

## V0.6
APK: descarte gradual em vez de cortes em bloco; dica de buffer a cada 5 s; ignora ":porta" no IP. PC: PIN e IP grandes na janela do QR. Java não compilado nem testado aqui. Pendente: login, layout, faders no APK, ganho de entrada ASIO, pacotes maiores.

## V0.7
Pacotes de 5 ms (240 frames): 200 por segundo em vez de 500. EXE e APK precisam ser da V0.7 juntos. APK ajustado ao novo pacote. PC: prioridade alta, buffer de captura padrão 256, ganho de entrada 0 a 18 dB. Java, Windows e aparelhos não testados.

## V0.8
Faders estilo mesa: PC (fader.py, escala em dB), navegador (três faixas verticais), APK (botão deslizante maior). Telas não testadas visualmente.

## V0.9
Login por canal (criado no PC, senha com hash). Teste: usuários 1 a 6, senha 1234 (trocar). APK: tela de login, um fader vertical longo, lembra o acesso. Login trafega em HTTP na rede local, sem criptografia. APK e telas não testados.

## V1.0
Cortes: APK com buffer adaptativo (40 a 200 ms) e servidor reenviando o pacote anterior. Identidade StageReturn (logo, ícone, cores, nomes). Sem teste em Windows/Android. Pendente do documento: barra superior e inferior, medidores LED, mute/master geral, tema claro, painel de configurações do app.

## V1.1
APK: entrada somente com IP e PIN (sem usuário e senha); botão de login removido do PC. APK não compilado nem testado aqui.

## V1.2
APK: reserva de saída do AudioTrack de 40 ms (antes 10 a 15 ms), crescendo a cada falha; contador "Falhas de saída" na tela. Java não compilado nem testado aqui.

## V1.3
PC: fundo preto puro e logo sem sombreado, faders maiores, canais estreitos à esquerda, painel lateral de configurações. Não visualizado no Windows.

## V1.4
APK: reconecta ao voltar para o app; menu "Ajustes de conexão" (buffer 20/40/80/150 ms, salvo). Java não compilado nem testado aqui.

## V1.5
Diagnóstico: botão "Gravar 20 s" no PC (som capturado) e no APK (som entregue à saída), em WAV nos Downloads. Sem teste em aparelhos; Java não compilado aqui.

## V1.6
PC: entrada "Som do computador (captura direta)" via WASAPI loopback (PyAudioWPatch), para evitar a Mixagem estéreo. Exige saída do Windows em 48000 Hz. Não testada em Windows.

## V1.7
APK: fader só responde ao toque no botão; novo layout (logo, painel do canal, escala em dB, medidor de LEDs, volume em destaque, Gravar e Trocar PIN dentro de Ajustes). Não testado em aparelho.

## V1.8
APK: áudio continua em segundo plano e com a tela apagada (serviço em primeiro plano com notificação); para em Desconectar ou ao fechar o app. Não testado em aparelho.

## V1.9
Nova interface do PC (ui.py): canais em toda a largura, faders metálicos, medidores segmentados, ícones, cabeçalho de status, painéis pela barra inferior. Conferida em tela virtual Linux (1366x710), não no Windows. fader.py foi removido.

## V2.0
PC: layout conforme a referência, um fader por canal, master geral real (nível, mudo, trava), painéis laterais. APK: filas menores para reduzir atraso e mostra a fila em ms. Não testado em aparelhos.

## V2.1
APK: buffer automático soma no máximo 40 ms (antes 160) e a saída começa em 20 ms (antes 40), para reduzir o atraso. Pode trazer algum corte. Não testado em aparelho.

## V2.2
APK: legenda dos números em Ajustes. Não testado em aparelho.
