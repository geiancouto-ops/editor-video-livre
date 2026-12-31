---
name: dot-video-editor
description: Editar vídeos reais locais por instruções em português, com cortes de pausas, transcrição, legendas animadas, revisão de tomadas e exportação MP4. Use para editar Reels, stories, aulas e vídeos institucionais com o motor Editor Vídeo Livre; não para criar cenas ou músicas protegidas.
---
# Editor Vídeo Livre

Trabalhe com a mídia original fornecida ou autorizada pelo usuário. O motor é local e conserva o original. Opere a partir da pasta da skill ou do repositório. Não envie vídeo, áudio, dados de estudantes ou transcrição a serviços externos sem autorização; a instalação inicial pode baixar dependências e pesos públicos do modelo.

1. Verifique Python, FFmpeg/FFprobe, ambiente virtual e dependências. A localização do script é `scripts/editor.py` relativa a esta skill. Instale as dependências de `scripts/requirements.txt` somente se faltarem; não reinstale a cada tarefa. Use o Python do ambiente disponível.
2. Execute `python scripts/editor.py analyze VIDEO --project PROJETO.json --language pt --format vertical` (ajuste formato, idioma e modelo à tarefa). Use `--local-only` se os pesos já existem e o usuário quer trabalhar offline; use `--no-transcribe` para material sem necessidade de legendas. Não use modelos distilados somente para inglês em português.
3. Leia o JSON, compare duração original e planejada e revise palavras com baixa confiança, nomes próprios, números e pausas. Se houver fala repetida, falso começo ou pedido de resumo, proponha cortes em tempos originais a partir da transcrição; não exclua contexto necessário. Preserve respiração natural. O detector de silêncio não identifica significado.
4. Quando instruções pedirem cortes específicos ou correção de texto, edite uma cópia do projeto: `keeps` contém intervalos originais ordenados e não sobrepostos, `words` usa os tempos originais. Veja [references/project.md](references/project.md). Apresente a seleção para revisão quando a intenção de remover conteúdo substantivo estiver incerta.
5. Renderize novo arquivo com `python scripts/editor.py render PROJETO.json --output SAIDA.mp4 --quality 1080 --style clean --srt`. Prefira margens quando não houver como confirmar o enquadramento; recorte central apenas após conferir. Não substitua a fonte.
6. Confirme duração, dimensões, sincronização das legendas, quadros e áudio final. Se a transcrição apresentar erros, corrija as palavras no projeto e renderize novamente. Entregue MP4 e, se desejado, SRT e projeto JSON. Informe o que não pôde ser testado; não afirme que a fala sintética de demonstração equivale a uma avaliação em vídeos naturais.

O motor v0.1 não contém GUI, autocrop por rosto, animações generativas ou reconhecimento infalível de erros de gravação. Não prometa esses recursos como disponíveis.
