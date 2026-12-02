# Instalação

A pasta que se instala é `skill/copiloto-de-vagas/`. Ela precisa ter o `SKILL.md` na raiz.

## No Claude (site e aplicativo)

1. **Ligue a execução de código.** Nos planos individuais (Free, Pro, Max): **Settings > Capabilities**, opção de criar e editar arquivos ("Code execution and file creation"). Em Team e Enterprise, quem administra a organização precisa liberar a execução de código e as skills.
2. **Gere o ZIP da skill.** Compacte a pasta `skill/copiloto-de-vagas` inteira (o ZIP deve conter a pasta `copiloto-de-vagas` com o `SKILL.md` dentro).
   ```bash
   cd skill
   zip -r copiloto-de-vagas.zip copiloto-de-vagas
   ```
   No Windows: clique com o botão direito na pasta `copiloto-de-vagas` > **Enviar para** > **Pasta compactada**.
3. **Envie.** Vá em **Customize > Skills**, clique em **+**, depois em **Create skill** e em **Upload a skill**, e escolha o ZIP.
4. A skill aparece na lista e pode ser ligada ou desligada quando você quiser.

Para o modo de acompanhamento, conecte também o seu e-mail (por exemplo, o conector do Gmail) e tenha a planilha de candidaturas acessível na conversa.

Fonte: [Use skills in Claude](https://support.claude.com/en/articles/12512180-use-skills-in-claude).

## No Claude Code

Copie a pasta para o diretório de skills pessoais:

```bash
mkdir -p ~/.claude/skills
cp -r skill/copiloto-de-vagas ~/.claude/skills/
```

Ou, para usar só dentro de um projeto, coloque em `.claude/skills/copiloto-de-vagas/` na raiz do projeto.

Fonte: [Extend Claude with skills](https://code.claude.com/docs/en/skills).

## Só os scripts

Não precisa instalar nada além do Python 3.10 ou mais novo:

```bash
git clone https://github.com/Nicolas-Clayton-Parpinelli/copiloto-de-vagas.git
cd copiloto-de-vagas
python skill/copiloto-de-vagas/scripts/detectar_golpe.py tests/exemplos/golpe_curso_pago.txt
```

Para rodar os testes:

```bash
pip install pytest
python -m pytest -v
```

## Primeiro uso

1. Copie `skill/copiloto-de-vagas/assets/perfil-modelo.md`, preencha com os seus dados e mande para o Claude na primeira conversa (ou guarde num lugar que ele consiga ler).
2. Se ainda não tem uma planilha de candidaturas, use as colunas de `assets/planilha-modelo.csv`.
3. Peça: "Confere meus e-mails dos últimos 2 dias e atualiza minha planilha de candidaturas."
