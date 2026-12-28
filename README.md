# Playground do controle

## O sapinho

Uma brincadeira para crianças pequenas: o sapo pula pela grama, nada na lagoa
e pode fazer caretas e outras brincadeiras. Caminhe até a porta da casinha
para entrar; por dentro, volte pela porta para sair. Os móveis e paredes são
obstáculos, mas o sapo pode deslizar ao longo deles. Dentro da casa há também
uma piscina: entre nela para nadar e use R1 para mergulhar, como no lago.
Ao chegar à cama, o sapo dorme; ao chegar à mesa, come a
minhoca do prato, que reaparece cinco segundos depois. A escada leva a outro
andar, onde fica o chuveiro: ao entrar nele, o sapo fecha os olhos e toma banho
segurando uma escova. Use a escada novamente para voltar.
No mesmo andar, aproxime-se da pia para o sapo escovar os dentes.
Ao se aproximar do penico verde, ele o usa por alguns segundos.
No térreo ou no banheiro, encoste no interruptor para apagar ou acender a luz
da casa. No escuro aparecem vagalumes que o sapo pode pegar com a língua;
o contador aumenta ao ingeri-los, e outro aparece após três segundos.

Na área externa, encoste na bolha no canto inferior direito para visitar o
fundo do lago. Ali o sapo nada em todas as direções e pode escorregar ao
encostar no topo do escorregador. A bolha no canto superior esquerdo leva de
volta à superfície. No fundo do lago, o pulo fica desabilitado.
Uma minhoca passeia pelo fundo: capture-a com a língua para aumentar o contador
de minhocas ingeridas. Outra aparece três segundos depois.

Execute com:

```bash
uv run jogo-sapo
```

Use o analógico esquerdo ou direcional para mover e o analógico direito para
mostrar e direcionar a língua. Os botões 0 a 7 fazem ações divertidas; Select
ou Start abrem o menu para adultos. No menu, use o direcional e o botão
2 (X) para escolher. A opção **Cenas** habilita ou desabilita a casa e o
acesso ao fundo do lago.
Em **Ações**, escolha a duração das atividades: rápida (3 segundos), normal
(5 segundos) ou lenta (10 segundos). A mudança vale para a próxima atividade;
os gestos curtos e a escada mantêm sua duração.
Uma música suave toca continuamente ao fundo, e cada gesto e atividade tem um
pequeno tema musical. A opção **Sons** do menu liga ou desliga as músicas e os
efeitos sonoros.
Para silenciar apenas a música ambiente, use **Música de fundo** no menu;
os temas das ações e os efeitos continuam ativos.

Toque a mosca com a língua para puxá-la até a boca. O contador mostra quantas
foram ingeridas, e outra mosca aparece após três segundos.

L2 (botão 6) levanta a mão esquerda e R2 (botão 7) levanta a mão direita.
Pressione os dois juntos para o sapo pular no lugar com braços e pernas abertos.
X (botão 2) abre a boca. R1 (botão 5) faz o sapo virar de costas na grama
ou mergulhar na água. O sapo incha e desincha continuamente.

No teclado, use WASD ou setas para mover, teclas 1 a 8 para as ações e Esc para
abrir o menu. Segure espaço para esticar a língua na direção do último movimento.
No menu, use as setas e Enter.

## Playground de diagnóstico

Um pequeno jogo em Python e Pygame para experimentar controles USB, incluindo
o **SHANWAN PS3/PC Gamepad**. Mova o boneco pela tela e acompanhe os valores
brutos de eixos, botões e direcionais em tempo real.

## Executar

Com [uv](https://docs.astral.sh/uv/):

```bash
uv run teste-controle
```

Ou, em um ambiente virtual com Python 3.13 ou superior:

```bash
pip install -e .
teste-controle
```

Conecte o controle antes ou durante a execução. O jogo usa o primeiro controle
disponível e tenta reconectar automaticamente. Uma sessão gráfica é necessária.

## Comandos

- Analógico esquerdo (eixos 0 e 1) ou direcional: mover.
- Analógico direito (eixos 2 e 3): mudar a direção do olhar.
- Botão 5: correr; botão 0: trocar cor; botão 1: voltar ao centro;
  botão 2: ligar/desligar rastro.
- Teclado: WASD ou setas, Shift para correr, C para cor, R para voltar ao
  centro, T para rastro e Esc para sair.

Os números são os que o Pygame recebe, não necessariamente os símbolos impressos
no controle. O mapeamento pode mudar conforme o sistema e o modo PS3/PC; use o
painel para descobrir os eixos e botões disponíveis. Eixos até 8 e botões até
32 são exibidos; os valores dos analógicos incluem uma zona morta para evitar
movimentos involuntários.
