# Acidentes, probabilidade, estatística e sociedade.

Revisitando meus estudos sobre probabilidade e estatística, me deparei com uma das maiores pedras no sapato de todo educador: **a comunicação**.

Veja, é rotineiro um profissional de liderança abordar alguém que está trabalhando de forma insegura e apontar que ele está "trabalhando errado"... e, apesar de corriqueira, essa é uma abordagem inadequada. Ela estimula a dicotomia, esbarra em preconceitos culturais e cria conflitos.

Afinal, o que significa "estar errado"? Bem, imagine um trabalhador batendo com a marreta numa peça enquanto a segura com a outra mão:

- para você, o **ERRO** é a exposição do trabalhador ao risco de amassar a própria mão com aquela marreta. A insegurança com a qual a tarefa discorre é o **ERRO**;
- para ele, que recebeu uma tarefa simples com a missão de entregá-la rápido, o **ERRO** foi seu ao interrompê-lo de forma arrogante e estabanada, gritando: "Parou, parou, tá tudo errado!" bem no meio da marretada;
- ele cumpria a tarefa de forma simples e rápida: ao cumprir a missão que lhe foi dada, ele fazia **CERTO**!
- você identificou o risco, interrompeu a tarefa e comunicou o risco para ele: ao cumprir o seu papel, você fez o **CERTO**!
- ele percebia a insegurança, mas confiava nas próprias habilidades e na concentração para não se ferir;
- para você, a autoconfiança é um fator de risco, só uma morsa poderia evitar que ele se machucasse.

Ambos estão certos, ambos estão errados, e essa conversa só termina de um jeito: um aponta o erro do outro e a sua autoridade o obriga a fazer da forma como você pediu... dois dias depois ele olha para o lado, vê que você não está lá e esmaga a própria mão com a marreta. Isso lhe parece um conto de fadas?

### Um paradoxo.

Na cabeça da maioria das pessoas trabalhar de forma insegura não é errado. A percepção do risco é pessoal e subjetiva em grau e valor, basta ver como alguém se sente confortável dirigindo bêbado a 100 km/h. Ele justifica: "Não faço isso todo dia" ou "É o que tem para agora". Mas observe como essa mesma pessoa reage ao ver um bebê de dois anos correndo com uma faca de churrasco na mão. Percebeu?

Comunicação é tudo.

O **ERRO** não é aquele ato inseguro isolado comunicado:

- o **ERRO** é a quebra de um acordo predefinido por segurança;
- o **ERRO** é ignorar os limites determinados para a proteção;
- o **ERRO** é tomar decisões que vão além da própria autonomia, custe o que custar, ignorando os impactos.

Mudar a abordagem nos permite encontrar a raiz do problema: talvez o líder nunca tenha orientado direito; talvez as regras nem existam na prática; ou, talvez sequer o trabalhador estivesse presente ali (a atenção estava presa em casa, longe dele, longe de você).

Percebeu? Comunicação é tudo...

### Mas onde a probabilidade e a estatística entram nessa reflexão, jovem Padawan?

Alguns experientes colegas já me disseram "Segurança não é poupança", não se acumula com o tempo. O problema é que da mesma forma o nosso cérebro é péssimo em calcular ou perceber o risco acumulado. Ao olharmos para um evento isolado o resultado ruim vai parecer improvável ou impossível (sabe o motorista bêbado?).

Como você reage quando ouve aquela frase, a clássica falácia do apelo à tradição (*Ad antiquitatem*) (ARISTÓTELES, 2010):

> **"Eu sempre fiz assim e nunca deu errado..."?**

Já presenciei pessoalmente reações bem inusitadas ou engraçadas, tanto do interlocutor quanto do locutor, mas vamos à estatística que existe por trás disso... sem esquecer da marreta:

#### (1) As definições

| Símbolo | Definição |
| --- | --- |
| $n$ | Número de tentativas |
| $P(s)$ | Probabilidade de sucesso |
| $P(e)$ | Probabilidade do erro |
| $P(i)$ | Probabilidade de sair ileso em $n$ tentativas |
| $P(a)$ | Probabilidade de pelo menos um acidente em $n$ tentativas |

#### (2) O evento isolado

Para a simulação, vamos assumir uma probabilidade conservadora de acerto de 99,9% em um único golpe de marreta. Isso significa que o golpe *acerta 999 vezes* a cada *1.000 tentativas* — ou seja, erra apenas 1 marretada a cada 1.000 desferidas (um acerto quase garantido).

```math
P(s) = 99{,}9\% = 0{,}999
```
```math
P(e) = 0{,}1\% = 0{,}001
```
<br>

#### (3) A lógica da repetição (eventos independentes)

Para sair ileso, ele precisa acertar a 1ª **E** a 2ª **E** a 3ª... até a `n-ésima` marretada:

```math
P(i) = (0{,}999)^n
```
<br>

Logo, a chance de sofrer pelo menos um acidente:

```math
P(a) = 1 - (0{,}999)^n
```
<br>

#### (4) O ponto de virada

Em qual marretada *(n)* a chance de esmagar a mão ultrapassa os 50% e vira um jogo de cara ou coroa?

*... P(a) precisa ser > 50%, resultando na seguinte inequação:*

```math
P(a) > 0,50
```
```math
\Rightarrow 1 - (0{,}999)^n > 0{,}50
```
<br>

*... isolando o termo exponencial da equação na desigualdade:*

```math
1 - (0{,}999)^n - 1 > 0{,}50 - 1
```
```math
\Rightarrow -(0{,}999)^n > -0{,}50
```
<br>

*... invertendo o sinal da desigualdade:*

```math
-(0{,}999)^n \times (-1) < -0{,}50 \times (-1)
```
```math
\Rightarrow (0{,}999)^n < 0{,}50
```
<br>

*... isolando (n):*

```math
\ln((0{,}999)^n) < \ln(0{,}50)
```
```math
\Rightarrow n \times \ln(0{,}999) < \ln(0{,}50)
```
<br>

*... invertendo a desigualdade:*

```math
\dfrac{n \times \ln(0{,}999)}{\ln(0{,}999)} > \dfrac{\ln(0{,}50)}{\ln(0{,}999)}
```
```math
\Rightarrow n > \dfrac{\ln(0{,}50)}{\ln(0{,}999)}
```
<br>

*... resolvendo:*

```math
n > \dfrac{-0{,}693147}{-0{,}0010005}
```
```math
\Rightarrow n \approx \mathbf{692,8}
```
<br>

### O veredito matemático.

Imagine que este trabalhador execute **20 marretadas** por dia nessa condição. Em **35 dias** de trabalho (um mês e pouquinho) ele chegará na **marretada 693**, e a probabilidade de acidente alcançará a taxa de **50,01%**.

A partir desse momento, nosso colega terá ultrapassado a linha do *"cara ou coroa"*.

Não será mais *sobre habilidade*, não será mais *sobre atenção*; não será sobre você *gritando* ou sobre o líder *saindo de perto para não ver*... Será sobre a *sorte* dele, e sobre o *tamanho da pancada*.

![risco de martelada ao longo do tempo](./images/images_acidente_probabilidade/evolucao_risco_marretada.jpg)

**E aí? Como você tem se comunicado?**

*Talvez ainda dê tempo.*

<br>

## Referência

ARISTÓTELES. Refutações sofísticas. In: \_\_\_\_\_\_. *Órganon*. Tradução, textos adicionais e notas de Edson Bini. 2. ed. Bauru: Edipro, 2010.
