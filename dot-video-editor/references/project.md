# Formato de projeto (schema 1)

O JSON é editável e a análise nunca altera a fonte.

- `source` e `source_sha256`: origem e identificação de integridade.
- `media`: duração original, dimensões, índices de áudio/vídeo.
- `words`: itens `{"start":1.25,"end":1.6,"text":"Olá","probability":0.92}`, todos na linha de tempo da fonte. Corrija texto mantendo tempo.
- `keeps`: intervalos em segundos na fonte, em ordem crescente; por exemplo `[[0,2.2],[4.5,7.1]]`. Renderizará 4,8 segundos. Evite cortar sílabas e deixar menos de 40 ms por trecho.
- `detected_silence`: registro informativo do detector de volume. Não controla a renderização.
- `settings`: `format` (original, vertical, horizontal, square), `fit` (pad/crop), `quality` (720/1080/2160), `style` (clean/editorial/impact), `captions` (booleano), `normalize_audio` (booleano).

Para remover uma tomada entre 10 e 15 segundos, subtraia esse intervalo de todos os intervalos mantidos, preserve margens e valide. As legendas são automaticamente recalculadas na linha de tempo final. Antes de recortar a imagem, inspecione a prévia; o recorte do motor é no centro, não por detecção de rosto.

Não inclua projetos reais, mídia de usuários, credenciais, caminhos pessoais ou pesos nos commits. Use fixtures sintéticas. 
