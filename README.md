# Editor Vídeo Livre

Motor de edição de vídeos **local, gratuito e open source**. Um projeto independente, sem relação com outros editores comerciais, pensado para quem quer automatizar cortes e legendas mantendo o controle da edição.

## Versão 0.1.0 (experimental)

- Detecção de pausas pelo áudio, com margem de segurança e proteção de palavras reconhecidas.
- Transcrição local e marcações por palavra com Faster Whisper (inclusive português).
- Arquivo JSON revisável: os trechos mantidos e as legendas podem ser corrigidos sem alterar o vídeo original.
- Legendas animadas com destaque da palavra falada, três estilos e exportação SRT.
- Exportação MP4 (H.264/AAC) em formato original, 9:16, 16:9 ou quadrado, até 2160p no lado curto; adequação por margens ou recorte central.
- Normalização de volume opcional, usando FFmpeg.
- Skill Codex incluída para editar os projetos por instruções em linguagem natural.

O motor não corta automaticamente erros de fala ou repetições: a skill propõe esses ajustes com base nas palavras e tempos, e permite revisão antes da exportação. Não há interface visual, rastreamento de rostos, IA de criação de animações ou múltiplas faixas nesta versão. A precisão da transcrição varia conforme a qualidade da fala e do áudio.

## Instalação (Windows / macOS / Linux)

Requisitos: Python 3.11 ou 3.12, FFmpeg e FFprobe com libx264, AAC, libass e fontes disponíveis no PATH.
Use os binários indicados em [ffmpeg.org/download.html](https://ffmpeg.org/download.html); no Windows, abra um terminal novo depois de configurar o PATH.

Windows (PowerShell):

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe dot-video-editor/scripts/editor.py --help
```

Linux/macOS:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python dot-video-editor/scripts/editor.py --help
```

A primeira transcrição baixa os pesos do modelo público do Faster Whisper (o modelo padrão é `small`, multilíngue). Depois disso, o processamento pode funcionar offline com `--local-only`. Para testes rápidos, `--model tiny` usa menos recursos, com menor precisão. `--device cuda` é opcional e requer NVIDIA/CUDA compatíveis com as dependências; CPU é o padrão. Não há assinatura, API paga, servidor próprio ou envio de vídeo pelo motor. O hardware e os custos de energia e internet não estão incluídos.

## Uso

Exemplos a partir da raiz do repositório, usando o Python do ambiente virtual:

```sh
python dot-video-editor/scripts/editor.py analyze "video.mp4" --project "projeto.json" --format vertical
python dot-video-editor/scripts/editor.py inspect "projeto.json"
python dot-video-editor/scripts/editor.py render "projeto.json" --output "reels.mp4" --quality 1080 --style editorial --srt --normalize
```

O primeiro comando apenas lê o vídeo. Ele cria um projeto JSON com os tempos na linha original, guarda a impressão digital do arquivo e sugere o que manter. Revise o projeto antes de exportar. O segundo comando exibe a duração planejada. O terceiro produz um **novo arquivo** no formato solicitado.

Outras opções:

- `--min-pause 1.0 --padding 0.2`: remove somente pausas maiores, preservando 0,2 s de borda.
- `--threshold -38`: limiar em dB, ajuste com cautela. Os cortes não atravessam palavras transcritas protegidas.
- `--keep-pauses`: não sugere cortes.
- `--no-transcribe`: analisa apenas o volume, sem gerar legendas.
- `--local-only --model /caminho/do/modelo`: não baixa pesos, usa arquivo local.
- `render --fit crop`: recorte central; examine o enquadramento antes de usar em pessoas. O padrão mantém o quadro completo.
- `render --no-captions`: não queima legendas no vídeo. `--srt` exporta texto separado.
- `--overwrite` permite substituir deliberadamente um arquivo de saída/projeto existente; o motor rejeita escrever sobre o vídeo original.
- `render --source outro-caminho.mp4` permite mover o vídeo se seu conteúdo não mudou.

A skill está em [dot-video-editor/SKILL.md](dot-video-editor/SKILL.md). Leia a documentação de projetos antes de alterar tempos manualmente.

## Como colaborar

1. Abre uma issue descrevendo uma necessidade concreta ou erro reproduzível (sem anexar dados pessoais).
2. Cria uma branch e adiciona testes.
3. Executa `python -m unittest discover -s tests -v`.
4. Envia o pull request com resultado verificado e limitações.

### Próximas versões
- Repetições e retomadas: sugestões de retake com revisão.
- Zooms pontuais, cortes rítmicos, recorte inteligente com rosto em segurança.
- Perfis de identidade visual configuráveis, títulos e recursos em camadas.
- Interface de edição com prévia, linha do tempo, desfazer/refazer.
- Instalador local e testes em Windows; edição mobile será avaliada depois.

## Licença

Código original sob MIT ([LICENSE](LICENSE)). Dependências e modelos mantêm suas próprias licenças. O repositório não distribui FFmpeg, pesos de IA, fontes ou arquivos de mídia de usuários. Consulte os projetos [Faster Whisper](https://github.com/SYSTRAN/faster-whisper) e [FFmpeg](https://ffmpeg.org/legal.html) para seus termos. 
