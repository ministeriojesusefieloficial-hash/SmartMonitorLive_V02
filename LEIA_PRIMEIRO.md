# SmartMonitor Live V0.2 — Mixer de retornos

Protótipo experimental para Windows e Android/Chrome. A V0.1 foi preservada. O motor UDP/WebSocket continua próprio; não foi incorporado código dos repositórios pesquisados.

## Instalação e uso no Windows

1. Extraia o ZIP em uma nova pasta. Instale Python 3.11 ou 3.12 com launcher (https://www.python.org/downloads/windows/).
2. Execute servidor/Instalar.bat. Internet necessária só para as dependências iniciais. A V0.2 adiciona numpy, scipy e qrcode/Pillow.
3. Execute servidor/Iniciar.bat. Permita Python no Firewall do Windows exclusivamente em redes privadas confiáveis. Portas TCP 8765 e UDP 8766.
4. Conecte PC e celulares à mesma rede, preferencialmente PC por Ethernet e celulares no Wi-Fi 5 GHz dedicado. Não use rede de visitantes com isolamento de clientes.
5. Clique em Teste com sinal baixo (não precisa da mesa). Use fone com fio e comece com volume baixo.
6. O mixer tem seis retornos fixos iniciais, renomeáveis pelo campo de nome. O círculo verde indica dispositivo conectado; clique nesse botão para abrir a janela de pareamento. Selecione o IP correto, escaneie o QR pelo celular ou copie a URL. O QR abre a página do retorno; toque em Conectar e ouvir.
7. No Windows ajuste o ganho de transmissão pelo fader, rota Canal 1/2/Estéreo/Mistura mono, MUDO e EQ (5 bandas, ±12 dB). O ganho padrão do servidor é 50%. No celular o volume local começa em 15% e pode ser ajustado sem interferir no servidor. Ex.: 50% no PC × 80% no celular resulta em 40% de amplitude relativa antes dos efeitos e do volume de hardware; não significa 40% de pressão sonora.
8. Salve uma cena com o nome desejado. A configuração (nome, rota, ganho, mute e EQ) fica no computador. Para carregar outra cena, pare a transmissão. Credenciais de pareamento são diferentes em cada sessão nova; associação persistente a login e descoberta automática nativa ainda não foram implementadas.
9. Para o receptor Android nativo, digite o IP e o PIN exclusivo de seis dígitos mostrado na janela (não existe mais PIN geral para o mixer). O código-fonte está em android; não há APK compilado. Ainda não há scanner integrado ou serviço em segundo plano. Com navegador basta usar o QR/URL. O navegador tem buffer maior.

Cada retorno admite um único receptor simultâneo no protótipo. Se um Android for desconectado, aguarde até quatro segundos para liberar o slot. Ao reiniciar o servidor, use o novo QR/PIN. Rede local, token/PIN sem TLS; não exponha portas à Internet. Use rede dedicada. QR não é login forte.

## Captura: duas opções válidas

A) Mesa USB ligada diretamente ao PC/notebook.
B) Mesa AUX 1 e AUX 2 → entradas de linha da interface de áudio externa → USB do PC/notebook.

A interface de áudio externa NÃO é necessariamente mais rápida. Compare os dados e a medição física com a mesma rede e o mesmo celular. Em AUX analógico, use entradas de linha apropriadas, phantom power desligado, ajuste o nível e consulte o manual.
O selector mostra as interfaces de captura expostas ao Windows. Clique em Atualizar depois de plugar o USB. Use ASIO nativo se disponível; caso contrário WASAPI (teste também exclusivo). Se houver incompatibilidade, teste outro driver/buffer. Frequência 48 kHz, PCM16; buffer solicitado 96 ou 128 amostras inicialmente, 0 para driver decidir, 192/256 se houver cortes. Com buffer reduzido podem acontecer estalos. Esta versão usa as primeiras duas entradas expostas; opção mono duplica entrada 1. Um master estéreo não é automaticamente duas mixagens independentes.

## Diagnóstico de latência

- No PC: driver, buffer solicitado, latência de entrada reportada pelo driver, fila de captura, avisos do driver e descartes.
- Por retorno: conectado/desconectado, RTT medido (ida e volta), fila reportada pelo receptor e cortes/descartes reportados. Navegador envia ping/pong WebSocket; app Android nativo envia RTT do HELLO/ACK UDP.
- No navegador: ajuste local de volume, buffer, fila, contadores e dicas.
- Rede ótima: RTT ≤6 ms; boa: >6 até 18 ms; instável: >18 até 35 ms; ruim: >35 ms. Limiares experimentais; RTT do navegador inclui agendamento/TCP, não é latência de áudio nem medida de estabilidade por si só.
- Captura reportada: baixa ≤5 ms, moderada >5 até 15 ms, elevada >15 ms; classificação experimental, nem todo driver mede com precisão.
- Latência real de ponta a ponta não é a soma simples dos indicadores. AudioTrack, ADC/DAC, relógios, filas, rede e driver podem adicionar atraso. Mesmo com rede ótima, o retorno pode estar atrasado.

### Medição física
Use um segundo gravador/interface estéreo: esquerda com a referência direta da mesa, direita com a saída analógica do telefone em nível de linha compatível. Use pulsos curtos espaçados (~1 s), nunca phantom na saída do telefone. Grave 10–30 pulsos e exporte WAV estéreo PCM16. No diretório servidor, rode:
    .venv\Scripts\python medir_latencia.py gravacao.wav
O script estima atrasos por transientes (mediana, p95, min, max) e é sensível a ruído e nível. Pode confirmar no Audacity. Alvo de pesquisa: 10–15 ms total, sem garantia. Compare USB direto e interface externa, 30–60 min com os músicos e um retorno de segurança.

## APK Android (ainda fonte)

Abra android no Android Studio. SDK 35, Gradle 8.9, JDK 17; se não houver wrapper, gere com Gradle 8.9 instalado: gradle wrapper --gradle-version 8.9. Use Gerar_APK.bat ou gradlew.bat assembleDebug. APK esperado app/build/outputs/apk/debug/app-debug.apk. Native AudioTrack com modo low latency quando aceito pelo hardware, UDP PCM, buffer configurável e volume local. Mantenha a tela aberta. O QR abre HTML; app nativo usa PIN/IP manual.

## Testes feitos neste ambiente

- 10 testes automatizados aprovados: PCM/rotas, 5 clientes legados, medição sintética, autenticação e sessões, ganho/mute independente, EQ 1 kHz +6 dB, persistência de cenas, RTT/estatísticas e PIN UDP exclusivo.
- Ensaio adicional: 6 retornos com EQ de cinco bandas ativo, 500 pacotes cada em loopback, 3000/3000 entregues, zero descarte de captura (cerca de 1 segundo). Não é métrica de Wi-Fi real.
- Python e JavaScript passaram verificação sintática. Windows GUI/captura física, QR renderizado na GUI e Android não foram testados aqui; falta Windows/SDK Android. QR requer qrcode/Pillow, incluídos nas dependências.
- Sem solo de monitoração no operador, compressor dedicado, autenticação de login persistente, descoberta automática, matriz multicanal USB arbitrária nem ajuste de relógio por resampling. Há teto digital PCM e rampas de ganho, mas isso não garante proteção auditiva. Comece baixo e não use diretamente em apresentação.

Para repetir:
    cd [pasta extraída]\SmartMonitorLive_V02
    servidor\.venv\Scripts\python -m unittest discover -s testes -v

## Referências de pesquisa (não incorporadas)

- https://github.com/anton1615/PC-Audio-Stream-to-Phone (MIT): UDP/Opus, buffer e Oboe.
- https://github.com/MengBad/lan-audio (MIT): PCM/Opus, mDNS.
- https://github.com/Daendaralus/vmcast (MIT): PCM UDP, AAudio.
- https://github.com/sonosaurus/sonobus (GPLv3): mixagem/ASIO, referências de rede.
- https://github.com/roc-streaming/roc-toolkit (MPL 2.0): correção de perda e relógios.
- https://github.com/google/oboe : biblioteca Android para baixa latência.

Avaliar e medir antes de migrar o motor. A licença de todas as dependências deve ser observada.
