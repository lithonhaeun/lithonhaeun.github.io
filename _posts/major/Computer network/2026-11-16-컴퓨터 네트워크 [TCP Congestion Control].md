---
title : 컴퓨터 네트워크 [TCP Congestion Control]
description: "혼잡이 왜 생기는지부터 AIMD·slow start·ssthresh로 이어지는 TCP 혼잡 제어, TCP fairness, CUBIC·ECN·QUIC까지 정리해요."
---

# TCP 혼잡 제어: 혼잡의 원리부터 fairness, QUIC까지

## 들어가며

앞에서부터 계속 "혼잡 제어, 혼잡 제어"라는 말을 써 왔는데요,<br>
이번 주에는 드디어 그 **혼잡**(congestion)을 제대로 다뤄볼 거예요!

목표는 세 가지예요.<br>
혼잡이 뭔지 이해하고, 네트워크에서 혼잡이 왜 생기는지 파악하고, TCP가 이걸 풀려고 어떤 알고리즘을 품고 있는지 이해하는 것입니다!

이번 글의 흐름은 이래요.

1. **Part 1 — Principles of Congestion Control:** 혼잡의 정의, 세 가지 시나리오로 보는 혼잡의 원인과 비용, 혼잡 제어의 두 가지 접근
2. **Part 2 — TCP Congestion Control:** sliding window 다시 보기, AIMD, slow start, 그리고 둘을 잇는 ssthresh
3. **Part 3 — TCP fairness와 그 너머:** AIMD는 왜 공평한지, UDP와 parallel TCP, [Optional] CUBIC·delay-based·ECN, TCP 타이머, QUIC

강의는 두 번에 나눠서 진행됐어요.<br>
첫 시간(약 58분)에 슬라이드 24까지 나갔고, 다음 시간(약 38분)에 복습을 한 번 하고 TCP fairness부터 전송 계층 마무리까지 쭉 갔어요.<br>
두 번째 시간 복습에서 새로 짚어 주신 내용은 해당하는 곳에 같이 넣어 뒀어요.

> 💡 Optional 표시가 붙은 슬라이드는 **시험에 안 나온대요.** 그림은 강의자료를 그대로 쓰지 않고 핵심만 새로 그렸어요.

---

## Part 1. 혼잡 제어의 원리

### 1-1. 혼잡이란 뭘까

사실 혼잡을 딱 정확하게 정의하기는 쉽지 않아요.<br>
강의자료에서는 informal하게 이렇게 말해요.<br>
**네트워크가 감당할 수 없을 만큼 많은 데이터가, 여러 소스에서, 너무 빠르게 들어오는 상황**이 congestion이라고요.

> too many sources sending too much data too fast for network to handle

"많은 소스, 많은 데이터, 빠르게" 세 개가 다 맞으면 혼잡인 건 분명해요.<br>
근데 하나쯤 조금 다르다고 혼잡이 아니라고 할 수도 없어요.<br>
그래서 이 정의는 외우기보다 **느낌**을 잡는 게 중요해요.

보내는 사람과 받는 사람이 있고 그 사이에 네트워크가 있죠?<br>
내가 보낸 데이터가 그 안에서 뭔가 막혀서 처리가 잘 안 되는 상황, 그게 혼잡이에요.

교통 네트워크를 떠올리면 쉬워요.<br>
명절에 차가 잔뜩 몰려서 가지도 못하고 계속 서 있는 상황, 우리 그걸 혼잡하다고 하잖아요.

### 1-2. 끝단(호스트)에서는 혼잡을 어떻게 알아챌까

![혼잡의 두 신호: 지연과 손실](/assets/img/major/computer-network/2026-11-16-컴퓨터-네트워크-tcp-congestion-control/tcp-congestion-control-1.png)

문제는 우리 대부분이 네트워크를 운영하는 사람이 아니라는 거예요.<br>
양 끝 호스트 A나 B에서 프로그램을 돌리거나 개발하는 사람이죠.<br>
A랑 B 입장에서는 중간에서 무슨 일이 벌어지는지 직접 볼 방법이 마땅치 않아요.

차 타고 가면 막히는 게 몸으로 느껴지지만, 집에 있으면 누가 알려 주지 않는 이상 거기가 막히는지 모르는 거랑 똑같아요.

그래서 호스트 입장에서 혼잡이 드러나는 모습(manifestations)을 봐야 하는데, 크게 두 가지예요.

- **긴 지연(long delays):** A에서 B로 패킷을 보내 봤더니 생각보다 훨씬 오래 걸려요. RTT는 계속 재고 있으니 충분히 알 수 있어요.<br>원인도 이미 배웠죠? four sources of packet delay 중에 transmission delay랑 propagation delay는 경로가 같으면 거의 안 변하고, processing delay는 그렇게 큰 값이 아니에요. 결국 **라우터 버퍼에 패킷이 쌓여서 queueing delay가 늘어난 것**이에요.
- **패킷 손실(packet loss):** 라우터 버퍼는 크기가 정해져 있어요. 그걸 넘으면(buffer overflow) 언젠가는 패킷이 버려질 수밖에 없어요. 그래서 내가 보낸 패킷이 도착 안 했다는 것 자체가 혼잡을 추론하는 근거가 돼요.

### 1-3. TCP 혼잡 제어는 loss 기반이 기본이에요

저는 딜레이를 재서 푸는 게 더 자연스러워 보였는데요,<br>
웃기게도 **TCP의 혼잡 제어는 loss 기반으로 동작하는 게 디폴트**래요!

옛날 컴퓨터는 느리고 성능도 제각각이라 딜레이로 재기가 기술적으로 힘들었을 거고,<br>
패킷 로스가 더 확실한 시그널이라는 이유도 있었을 거라고 하셨어요.<br>
어쨌든 직관적인 딜레이가 아니라 <mark>패킷 로스로 푸는 게 일반적인 접근</mark>이라는 건 꼭 기억해 둬요.

### 1-4. Flow control이랑은 다른 문제예요

![flow control과 congestion control 비교](/assets/img/major/computer-network/2026-11-16-컴퓨터-네트워크-tcp-congestion-control/tcp-congestion-control-2.png)

수신 버퍼가 넘치지 않게 하는 flow control이랑 헷갈리기 쉬운데요,<br>
혼잡 제어가 다루는 건 **중간에 있는 네트워크**에서 벌어지는 문제예요.

- **Flow control:** 한 sender가 한 receiver한테 너무 빠르게 보내요 (one sender too fast for one receiver)
- **Congestion control:** 너무 많은 sender가 너무 빠르게 보내요 (too many senders, sending too fast)

Flow control은 TCP 표준에 들어간 뒤로 수십 년 동안 사실상 안 바뀌었대요.<br>
반면에 혼잡 제어는 지금도 계속 업데이트되고 있어요.<br>
기본 알고리즘은 그대로지만, 예를 들어 딜레이가 엄청 긴 위성 네트워크가 나오면 거기 맞는 알고리즘을 새로 만들어야 하거든요.<br>
그래서 네트워크 분야의 **top-10 문제** 중 하나로 불리고, 지금도 정말 많은 사람이 연구하고 있대요.

---

## Part 1. 혼잡의 원인과 비용: 세 가지 시나리오

이제 네트워크에서 실제로 왜 혼잡이 생기는지 볼 차례예요.<br>
아주 단순한 상황부터 시작해서 조금씩 현실적으로 바꿔 가볼게요!

### 2-1. 시나리오 1: 버퍼가 무한한 라우터 하나

![시나리오 1: 구성, throughput, delay](/assets/img/major/computer-network/2026-11-16-컴퓨터-네트워크-tcp-congestion-control/tcp-congestion-control-3.png)

여러 사용자가 데이터를 빠르게 보내는 상황을 모델링하려고, 호스트 A와 B가 데이터를 보내는 그림을 생각해 봐요.

- 중간에 공용 라우터가 하나 있고, 버퍼는 **무한**해요 (one router, infinite buffers).
- 입력·출력 링크의 capacity는 R이에요. 라우터에서 나가는 케이블은 하나뿐이고 그 레이트가 R이에요.
- 애플리케이션이 데이터를 만드는 속도를 **λin**, 받는 쪽에서 실제로 잰 throughput을 **λout**이라고 해요.
- 재전송은 일단 생각 안 해요 (no retransmissions needed).

**Throughput 관점.**<br>
A와 B가 같은 속도로, 0부터 시작해서 보내는 속도를 조금씩 올린다고 해 봐요.<br>
이론적으로는 문제없이 라우터를 지나가니까 출력도 입력에 비례해서 쭉 올라가요.<br>
(실제로 재 보면 딜레이 때문에 이론값이랑 measured throughput이 조금 다르지만, 여기서는 이론만 볼게요.)

근데 두 호스트가 출력 링크 하나(R)를 같이 쓰고 있잖아요?<br>
그래서 <mark>R/2까지는 잘 올라가는데 그 이상은 못 올라가요.</mark><br>
더 밀어 넣어도 출력 링크가 R로 막혀 있어서 그래요. 이론적으로 깔끔하게 나눠 쓴다면 반반씩 나눠 먹는 거죠 (maximum per-connection throughput: R/2).

**Delay 관점.**<br>
실험 조건이 고정돼 있어서 propagation, transmission, processing delay는 다 정해져 있고, 결국 변하는 건 queueing delay뿐이에요.<br>
속도를 올릴수록 새 패킷이 도착했을 때 앞에 패킷이 쌓여 있을 확률이 커지는데, 이게 누적돼요.<br>
입력이 적을 땐 딜레이가 별로 안 늘다가, 중간쯤부터 갑자기 가파르게 늘고, **R/2 근처에서는 무한대에 가까워져요.**

왜 그럴까요?<br>
버퍼가 무한대라서 그래요.<br>
패킷 하나가 도착했을 때 앞에 쌓여 있는 패킷 개수를 확률적으로 모델링해 보면, 버퍼가 무한하다는 건 무한대에 가까운 패킷이 쌓여 있을 확률도 0이 아니라는 뜻이에요.<br>
레이트를 올리면 그 확률이 커지고, 그게 쌓이면서 딜레이가 확 늘어나요 (large delays as arrival rate approaches capacity).

즉 **아주 이상적인 시스템에서도 혼잡은 충분히 생길 수 있고**,<br>
이렇게 늘어나는 딜레이를 보면 혼잡이 생겼다는 걸 알 수 있어요.

### 2-2. 시나리오 2: 버퍼가 유한하면 재전송이 생겨요

시나리오 1은 버퍼가 무한하다고 했으니까 현실적이진 않죠.<br>
무한 버퍼에서는 보내 놓기만 하면 도착은 보장되고, 시간이 엄청 걸릴 뿐이에요. 그래서 재전송도 필요 없었어요.<br>
하지만 버퍼가 유한하면 패킷이 손실되고, 보내는 쪽은 손실되거나 타임아웃된 패킷을 **재전송**할 수밖에 없어요 (sender retransmits lost, timed-out packet).

ARQ에서 배웠듯이 재전송은 전송 계층이 해요.<br>
여기서 속도를 두 가지로 나눠서 봐야 해요.

- **λin:** 애플리케이션이 보내는 원래 데이터의 속도예요. 애플리케이션 계층의 입력과 출력은 같아요 (λin = λout).
- **λ'in:** 재전송까지 포함해서 전송 계층이 실제로 내보내는 속도예요. 재전송이 더해지니까 **λ'in ≥ λin**이에요.

![시나리오 2: λin과 λ'in, 세 가지 경우의 throughput](/assets/img/major/computer-network/2026-11-16-컴퓨터-네트워크-tcp-congestion-control/tcp-congestion-control-4.png)

**이상화 1 — perfect knowledge.**<br>
sender가 라우터 버퍼에 빈자리가 있을 때만 보낸다고 해 봐요. 당연히 비현실적인 가정이에요.<br>
재전송에 대비해서 카피는 두지만, free buffer space를 노려서 보내니까 손실이 없어요.<br>
그러면 시나리오 1이랑 다를 게 없어서, 입력을 늘린 만큼 출력도 R/2까지 그대로 늘어나요.

**이상화 2 — some perfect knowledge.**<br>
실제로는 버퍼 상황을 알 수가 없죠.<br>
버퍼가 꽉 차 있으면(no buffer space!) 패킷은 버려지고, sender는 패킷이 손실됐다는 걸 알 때만 다시 보낸다고 해 볼게요.<br>
운 좋게 버퍼가 비어 있을 때만 전달되니까, 입력을 아무리 늘려도 출력이 그만큼 안 나오고 그래프가 꺾여요.<br>
R/2로 보낼 때 그중 일부는 재전송이니까, 네트워크 capacity 일부가 재전송에 낭비되는 거예요 ("wasted" capacity due to retransmissions).

**현실적인 시나리오 — un-needed duplicates.**<br>
여기에 하나가 더 있어요.<br>
패킷이 손실되지 않았는데 queueing delay 때문에 늦게 도착하면, ACK가 제때 안 와서 타임아웃이 나요.<br>
그러면 첫 패킷이 이미 도착했는데도 똑같은 걸 또 보내고, 두 개가 다 전달돼요 (sender times out prematurely, sending two copies, both of which are delivered).<br>
상대는 이미 잘 받았는데 중복으로 보낸 거니까, 완전 낭비죠...<br>
그래서 throughput은 생각보다 훨씬 더 낮아져요.

정리하면, 혼잡이 생기면 재전송이 생길 수밖에 없고,<br>
그 재전송에는 진짜 손실 때문인 것도 있지만 타임아웃 때문에 생기는 중복 재전송도 있어요.<br>
강의자료는 이걸 혼잡의 "costs"라고 불러요.

- 같은 수신 throughput을 얻으려고 더 많은 일(재전송)을 해야 해요.
- 쓸데없는 재전송 때문에 링크가 한 패킷의 사본을 여러 개 실어 나르고, 최대로 낼 수 있는 throughput이 줄어들어요.

여기까지만 보면 혼잡이 그렇게 큰 문제처럼 안 보일 수도 있어요.<br>
"reliable하게 보내려면 어쩔 수 없지 뭐" 하고 넘어갈 만하죠.<br>
진짜 문제는 다음 시나리오예요!

### 2-3. 시나리오 3: 멀티홉과 congestion collapse

![시나리오 3: 멀티홉과 congestion collapse](/assets/img/major/computer-network/2026-11-16-컴퓨터-네트워크-tcp-congestion-control/tcp-congestion-control-5.png)

이번엔 호스트가 4개(four senders)고, 라우터 4개가 네트워크에 대칭으로 놓여 있어요(multi-hop paths).<br>
각 호스트의 flow는 라우터 두 개를 지나고, 서로 엇갈려서 라우터를 같이 써요.<br>
라우터 하나를 flow 두 개가 쓰니까 각자 R/2씩 나눠 쓸 수 있는 상황이고, 버퍼는 유한하고, 타임아웃이랑 재전송도 일어나요.

여기서 λin이랑 λ'in을 계속 올리면 이상한 일이 생겨요.

- **A의 flow**(A → C)는 문제의 라우터에 바로 붙어 있어서 첫 홉으로 들어와요. A는 재전송까지 포함해서 열심히 데이터를 밀어 넣어요.
- **D의 flow**는 앞의 라우터를 한 번 거쳐서 오니까, 첫 번째 버퍼에서 운 나쁘게 손실될 수도 있어요. 살아남아서 두 번째 버퍼에 와도, 그 버퍼는 A의 패킷이 잔뜩 차지하고 있어요.

자리가 있으면 보내지고 없으면 버려지는 게 반복되다 보면,<br>
A는 첫 홉까지는 throughput을 어느 정도 지키지만, 두 번째 홉을 거쳐 오는 D의 flow는 줄어들 수밖에 없어요.<br>
A의 λ'in을 엄청 올리면 위쪽 큐에 도착하는 D의 패킷은 전부 버려지고, **D의 throughput은 0으로 가요.**

근데 문제는 이 그림이 **대칭**이라는 거예요.<br>
모두가 서로의 두 번째 홉을 눌러 버리는 구조라서, 결국 4개 호스트 전부 두 번째 라우터에서 throughput이 0에 가까워지고 실제 출력 throughput도 0에 가까워져요.<br>
그래프로 보면 처음엔 조금씩 올라가다가, 어느 순간 꺾이고, R/2쯤에서는 오히려 바닥을 쳐요. 와 진짜 바닥이네요...

이렇게 혼잡 때문에 성능이 조금 떨어지는 정도가 아니라 서로 데이터를 못 보내는 상황을 **congestion collapse**라고 해요.<br>
혼잡으로 멸망했다는, 아주 극단적인 표현이에요.

강의자료가 짚는 비용이 하나 더 있어요.<br>
<mark>패킷이 버려지면, 그 패킷을 나르느라 upstream에서 쓴 전송 capacity랑 버퍼링도 전부 낭비된 거예요.</mark>

### 2-4. Insights: 지금까지 정리

- throughput은 capacity를 절대 못 넘어요.
- capacity에 가까워질수록 delay가 커져요.
- loss랑 재전송은 유효 throughput을 줄여요.
- 쓸데없는 중복은 유효 throughput을 더 줄여요.
- downstream에서 손실된 패킷 때문에 upstream의 전송 capacity랑 버퍼링이 낭비돼요.

### 2-5. 수업 중에 나온 질문들

**Q. 전송 지연이나 전파 지연은 혼잡이랑 별로 상관없나요?**<br>
별로 상관없대요.<br>
보통 정해진 값이라서, 같은 경로를 쓰면 혼잡의 큰 원인이 되긴 어려워요.<br>
다만 propagation delay가 기냐 짧냐에 따라 혼잡이 얼마나 심해지는지 같은 특성에는 영향을 줄 수 있대요.

**Q. 이 throughput 그래프 모양을 보고 혼잡을 판단해서 알려 주면 되지 않나요?**<br>
많이 나오는 좋은 질문이래요.<br>
근데 이 그래프는 호스트 수가 고정된 상황을 가정한 모양이에요.<br>
호스트 수나 애플리케이션이 보내는 속도가 바뀌면 모양도 바뀌니까, 그래프만 보고 판단하는 건 현실적이지 않아요.<br>
대신 버퍼에 남아 있는 양 같은 다른 정보를 보고 "지금 혼잡하니까 덜 보내"라고 알려 주는 건 충분히 가능하고 의미도 있대요. (바로 다음에 나오는 network-assisted 방식이에요!)

> 💡 **원인이랑 결과를 헷갈리지 말기!**<br>
> 혼잡이 생겨서 딜레이가 길어지는 거지, 딜레이가 길어져서 혼잡이 생기는 게 아니에요.

---

## Part 1. 혼잡 제어의 두 가지 접근

이제 혼잡이 뭐고, 네트워크 참여자들의 어떤 행동 때문에 생기는지 알았어요.<br>
그럼 이걸 제어하는 기술이 필요하겠죠? 크게 두 가지 접근이 있어요.

![end-end와 network-assisted 혼잡 제어](/assets/img/major/computer-network/2026-11-16-컴퓨터-네트워크-tcp-congestion-control/tcp-congestion-control-6.png)

### 3-1. End-end congestion control (종단간 혼잡 제어)

**TCP가 쓰는 방식**이에요!<br>
네트워크는 가만히 있고(no explicit feedback from network), 양 끝 호스트가 스스로 알아낸 정보만으로, 또는 둘 사이 연결로 정보를 맞춰 가면서 혼잡 상황을 추론해요(congestion inferred from observed loss, delay).<br>
그리고 그걸 바탕으로 혼잡에 대응하는 제어 알고리즘을 돌려요.

두 호스트는 네트워크 안에서 무슨 일이 벌어지는지 모르니까, 직접 데이터를 보내 보면서 겪은 패킷 로스랑 딜레이로 추론(infer)하는 거예요.<br>
물론 여기서 AI를 쓴다는 말은 아니에요 ㅎㅎ<br>
정해진 알고리즘으로 "이건 혼잡에 가까운 상황이니까 이렇게 처리할게"라는 설계를 TCP가 한다는 뜻이에요.

### 3-2. Network-assisted congestion control

아까 질문처럼, **네트워크가 혼잡이 생겼다는 걸 직접 알려 주는** 방법도 있어요.<br>
혼잡한 라우터가 자기를 지나가는 flow의 송수신 호스트한테 "지금 여기 혼잡하니까 보내는 양을 줄이든지 다른 길로 가든지 해"라고 피드백을 줘요.<br>
혼잡 정도를 알려 줄 수도 있고, 보낼 속도를 직접 정해 줄 수도 있어요(may indicate congestion level or explicitly set sending rate).

문제는 라우터가 엄청 많고, 각 TCP가 자기 데이터가 어느 경로로 흘러가는지 알 권한도 보통 없다는 거예요.<br>
그래서 만들기도 쉽지 않고 scalability 면에서도 쉽지 않아요.<br>
일부 제한된 경우에만 쓰고, 학부에서는 이런 게 있다 정도로만 다룬대요.<br>
실무에서는 **TCP ECN** 같은 기술로 만날 수 있고, ATM, DECbit 프로토콜에서도 쓰인 적이 있어요.

두 방식을 짝지어서 기억해 두면 편해요.<br>
네트워크는 가만히 있고 끝단이 추론하면 end-end, 라우터가 직접 알려 주면 network-assisted예요.

---

## Part 2. TCP의 혼잡 제어

지금까지는 혼잡이랑 혼잡 제어에 대한 일반론이었어요.<br>
이제 TCP가 실제로 어떻게 동작하는지 넘어가볼까요?

### 4-1. TCP sliding window 다시 보기

![sender sequence number space와 cwnd](/assets/img/major/computer-network/2026-11-16-컴퓨터-네트워크-tcp-congestion-control/tcp-congestion-control-7.png)

TCP sliding window에서 배운 걸 다시 가져와 볼게요.<br>
TCP가 데이터를 보내는 양은 send window로 제한돼요.<br>
sender는 보냈지만 아직 ACK를 못 받은(in-flight) 데이터가 cwnd를 넘지 않게 해요.

> LastByteSent − LastByteAcked < cwnd

이걸 이론적으로 분석해 보면, **한 RTT 동안 congestion window(cwnd)만큼 데이터를 보낸다**고 모델링해도 대충 맞아요.<br>
cwnd만큼 보내고, RTT 동안 ACK를 기다렸다가, 또 보내는 거예요.

$$\text{TCP rate} \approx \frac{\text{cwnd}}{\text{RTT}} \ \text{bytes/sec}$$

stop-and-wait에서 pipelining으로 넘어가는 과정을 떠올리면 납득이 돼요.<br>
cwnd가 1이면 하나 보내고 ACK 받는 데 한 RTT가 걸리고, 그동안 보낸 양은 세그먼트 1개예요. 그러니까 레이트는 1 세그먼트/RTT죠.<br>
윈도를 늘리면 ACK가 여러 개 오는데, 이걸 하나로 퉁쳐서 보면 한 RTT 동안 cwnd개의 세그먼트를 채워서 보내는 거예요.<br>
그래서 어느 정도 크기까지는 위 공식처럼 cwnd/RTT가 돼요.

cwnd는 관찰한 네트워크 혼잡에 맞춰서 계속 조절돼요.<br>
이게 바로 TCP 혼잡 제어의 구현이랍니당!

**swnd = min(rwnd, cwnd).**<br>
앞에서 send window 크기 swnd는 min(rwnd, cwnd)라고 했죠?<br>
이번 파트에서는 수신 버퍼가 충분히 커서 advertised window(rwnd)가 무한대라고 가정해요.<br>
그러면 swnd = cwnd가 되고, flow control 영향은 빼고 분석할 수 있어요.<br>
그리고 이번 슬라이드들은 cwnd를 byte가 아니라 **MSS 단위**(세그먼트 개수)로 쓰는 경우가 많아요.

---

## Part 2. AIMD: Additive Increase, Multiplicative Decrease

아쉽게도 TCP 혼잡 제어는 알고리즘 하나로 끝나지 않고, **여러 알고리즘이 섞여서 동작**해요.<br>
그래서 하나하나 기억하고, 그게 어떻게 합쳐지는지 정확하게 아는 게 진짜 중요해요.<br>
첫 번째가 AIMD예요.

### 5-1. 기본 아이디어

sender는 패킷 로스(혼잡)가 나기 전까지 보내는 속도를 올리고, 로스가 나면 속도를 낮춰요.<br>
TCP 속도는 결국 cwnd/RTT라고 했으니까, <mark>속도를 올린다는 건 결국 cwnd를 늘린다는 말이랑 같아요.</mark><br>
왜 갑자기 윈도 얘기가 나오는지, 이 연결을 꼭 이해하고 넘어가요!

- **Additive Increase:** 전송에 성공하면, 즉 혼잡이 없다고 보면, 로스가 감지될 때까지 매 RTT마다 cwnd를 1 MSS씩 **더해서** 늘려요.
- **Multiplicative Decrease:** 패킷 로스가 나면 혼잡으로 보고, cwnd를 **곱하기로** 확 줄여요. 로스가 날 때마다 절반으로요.

다른 교재에서는 AIMD를 **congestion avoidance**라고 부르기도 한대요.<br>
뒤 그림에서도 이 이름이 나오니까 같은 거라고 기억해 둬요.

두 동작의 느낌 차이를 꼭 잡아야 해요.<br>
Additive increase는 RTT마다 일정한 값만 올리니까 **엄청 보수적**이에요.<br>
지난 라운드에 패킷 3~4개를 bottleneck link에 채워 넣어서 손실 없이 성공했으면, "1개 정도는 더 넣어도 버퍼에 큰 문제 없겠지?" 하고 하나를 덧붙여서 보내는 식이에요.<br>
반대로 multiplicative decrease는 **아주 급하게** 줄여서 혼잡을 빨리 풀려는 동작이에요.<br>
절반으로 줄일 수도 있고, 아예 1 MSS부터 다시 시작할 수도 있어요.

### 5-2. Sawtooth behavior

![AIMD와 sawtooth behavior](/assets/img/major/computer-network/2026-11-16-컴퓨터-네트워크-tcp-congestion-control/tcp-congestion-control-8.png)

이 알고리즘을 시간에 따라 보면, 일정한 값을 더하니까 기울기가 일정한 직선으로 올라가요.<br>
그러다 갑자기 곱하기로 뚝 떨어지고, 다시 성공하면 올라가고, 또 떨어지고를 반복해요.<br>
톱날처럼 생겨서 **sawtooth behavior**라고 불러요. 강의자료는 이걸 "bandwidth를 탐색하는(probing for bandwidth)" 동작이라고 표현해요.

이 동작은 **매 RTT마다** 일어나요.<br>
데이터를 보내 보고 ACK를 받아야만 혼잡이 났는지 새로 알 수 있거든요. ACK가 없으면 알 방법이 없어요.<br>
한 RTT 동안 로스가 났다는 걸 알면 확 줄이고, 안 났으면 일정한 값으로 계속 늘려요.<br>
슬라이드의 "until loss detected"가 바로 이 뜻이에요.

### 5-3. Additive increase를 그림으로 보면

![additive increase: cwnd 4, 5, 6](/assets/img/major/computer-network/2026-11-16-컴퓨터-네트워크-tcp-congestion-control/tcp-congestion-control-9.png)

cwnd가 4라고 해 볼게요.<br>
그림의 숫자는 byte가 아니라 **MSS 기준 세그먼트 개수**예요.<br>
이론 분석에서는 보통 MSS 단위를 쓰니까, 세그먼트 개수로 생각하는 게 훨씬 편해요.

cwnd = 4면 세그먼트 4개가 가고, delayed ACK가 없다고 보면 ACK가 하나씩 돌아와요.<br>
네 번째 ACK까지 오는 걸 한 RTT로 봐요.<br>
ACK가 잘 올 때마다 4 → 5 → 6 → 7처럼 하나씩 늘리는 것, 이게 additive increase예요.

### 5-4. Multiplicative decrease: Tahoe와 Reno

![TCP Tahoe와 TCP Reno의 multiplicative decrease](/assets/img/major/computer-network/2026-11-16-컴퓨터-네트워크-tcp-congestion-control/tcp-congestion-control-10.png)

곱해서 줄이는 방법은 두 가지예요.

**Triple duplicate ACK → 절반으로 (TCP Reno).**<br>
상수를 곱해서 줄이는 방법, 즉 cwnd에 1/2을 곱하는 거예요.<br>
사실 TCP는 원래 이렇게 안 했고, 나중에 TCP Reno라는 패치에서 들어왔대요.<br>
triple duplicate ACK는 fast retransmit 상황이에요. 하나 정도는 손실됐지만 나머지는 잘 도착했다는 뜻이에요.<br>
버퍼가 잠깐 넘쳐서 하나가 날아갔지만 뒤에 오는 건 받아 줄 여유가 있었던 거니까, **심각하지 않은 혼잡**으로 볼 수 있어요.<br>
cwnd를 줄이는 건 결국 TCP 성능을 떨어뜨리는 일이니까, 이럴 땐 절반만 줄여도 괜찮지 않을까? 하는 생각에서 나온 패치예요.

**Timeout → 1 MSS로 (TCP Tahoe, 디폴트).**<br>
디폴트는 타임아웃으로 로스를 감지하면 cwnd를 1 MSS로 떨어뜨리는 거예요. 지금 cwnd로 나눠 버리는 셈이죠.<br>
속도는 갑자기 확 떨어지지만, 모두가 보내는 양을 팍 줄이니까 네트워크 혼잡은 바로 풀릴 수 있어요.<br>
아주 보수적인 접근이에요.

여기서도 **loss 기준**이라는 걸 기억해요!<br>
혼잡의 결과로 지연도 생기고 로스도 생기지만, TCP는 로스를 기준으로 설계돼 있고 지연은 전혀 안 봐요.

### 5-5. Why AIMD?

얼핏 보면 "괜찮을 땐 천천히 올리고 혼잡하면 확 떨어뜨린다" 정도라 별로 대단해 보이진 않죠?<br>
근데 AIMD는 이론적으로 **엄청 좋은 분산 알고리즘**이래요.<br>
비동기로 동작하는 분산 알고리즘(a distributed, asynchronous algorithm)인데, 네트워크 전체에서 다들 다른 속도로 보내고 있어도 혼잡이 생기면 대응해서 정상 상태로 돌아가는 성질이 수학적으로 증명돼 있어요.

- 혼잡한 flow들의 속도를 네트워크 전체에서 최적화해요.
- 바람직한 안정성(stability)을 가져요.

그래서 TCP의 기본 알고리즘으로 쓰여요.

**Q. AIMD는 공평하지 않은 알고리즘 아닌가요?**<br>
그렇게 생각할 수도 있지만, AIMD로 돌리면 결국 fair한(공평한) 결과로 간다는 게 증명돼 있대요.<br>
아주 중요한 이슈라서 뒤의 TCP fairness에서 그림으로 확인해볼게요!

---

## Part 2. TCP slow start

두 번째 알고리즘은 **slow start**예요.<br>
이름 때문에 천천히 보내는 줄 알기 쉬운데, 실제로는 **처음에만 느리고 엄청 빠르게 속도를 올리는** 알고리즘으로 유명해요.<br>
AIMD랑 비교하면 그렇다는 말이에요.

연결이 시작되면 첫 로스가 나기 전까지 속도를 지수적으로 올려요.

- 처음엔 cwnd = 1 MSS에서 시작해요 (initially cwnd = 1 MSS).
- ACK를 하나 받으면 cwnd가 2, 두 개에 대한 ACK를 받으면 4, 한 라운드 더 지나면 8이 돼요.

![slow start: 1, 2, 4, 8과 AIMD 비교](/assets/img/major/computer-network/2026-11-16-컴퓨터-네트워크-tcp-congestion-control/tcp-congestion-control-11.png)

실제 구현은 **ACK가 확인해 준, 이번에 새로 전송이 끝난 데이터 크기만큼 cwnd를 늘리는 것**이에요(done by incrementing cwnd for every ACK received).<br>
그 결과 1 → 2 → 4 → 8처럼 라운드(RTT)마다 2배씩 늘어나요(double cwnd every RTT).<br>
원래 동작은 "ACK마다 더하기"이고, 그 결과가 "RTT마다 2배"라는 걸 정확하게 구분해서 기억해 둬요!

> summary: initial rate is slow, but ramps up exponentially fast

AIMD는 한 RTT에 세그먼트 1개 정도밖에 안 늘리잖아요.<br>
그거에 비하면 slow start는 진짜 빨라용.

---

## Part 2. Slow start에서 congestion avoidance로

실제 TCP에서는 slow start랑 AIMD가 **합쳐져서** 동작해요.<br>
처음엔 cwnd가 작으니까 slow start로 빠르게 레이트를 올리고, 어떤 선을 넘으면 AIMD로 바꿔요.

### 6-1. ssthresh: 알고리즘을 바꾸는 기준점

그 기준이 **slow start threshold**(ssthresh)라는 변수예요.<br>
이 값은 계속 바뀌어요.

- cwnd < ssthresh 이면 **slow start** (지수 증가)
- cwnd ≥ ssthresh 이면 **AIMD** (선형 증가)
- 로스가 나면 ssthresh는 **로스 직전 cwnd의 1/2**로 정해져요

강의자료의 질문도 이거예요. "지수 증가는 언제 선형으로 바꿔야 할까?"<br>
답은 "cwnd가 타임아웃 직전 값의 절반에 도달했을 때"예요.

ssthresh는 이렇게 이해하면 돼요.<br>
정확한 추정치는 아니지만, **bottleneck link 버퍼를 채우는 데 큰 무리가 없을 거라고 TCP가 기억해 두는 기준값**이에요.<br>
그래서 거기까지는 빠르게 올려도 괜찮다고 보는 거죠.<br>
근데 로스가 났다는 건 이 기준값을 고쳐야 한다는 뜻이에요.<br>
그래서 로스가 나면 cwnd만 줄이는 게 아니라 <mark>ssthresh도 같이 줄인다</mark>는 걸 꼭 기억해요!

### 6-2. 그림 예시: ssthresh = 16에서 시작

![ssthresh = 16에서 시작한 cwnd의 변화](/assets/img/major/computer-network/2026-11-16-컴퓨터-네트워크-tcp-congestion-control/tcp-congestion-control-12.png)

1. **Slow start.** 1 → 2 → 4 → 8 → 16까지 올라가요.
2. **AIMD(additive increase).** 16에 닿은 뒤로는 16 → 17 → 18 → 19 → 20. 라운드(RTT)마다 로스 없이 ACK가 잘 왔다는 뜻이에요.
3. **Timeout 발생 (cwnd = 20).** 재전송은 안에서 알아서 처리하고, 동시에 cwnd를 **1 MSS**로 낮춰요. ssthresh는 그때 cwnd의 절반인 **10**이 돼요.
4. **다시 slow start.** 1 → 2 → 4 → 8, 그리고 10까지 올라간 다음 AIMD가 동작해서 11 → 12.
5. **Triple duplicate ACK 발생 (cwnd = 12).** fast recovery 패치(TCP Reno)가 있으면 cwnd를 절반인 **6**으로 줄이고, ssthresh도 6이 돼요. 그래서 slow start 없이 바로 AIMD로 6 → 7 → 8.

### 6-3. Timeout vs Triple duplicate ACK

여기 정말 정확하게 기억해야 해요.<br>
**둘 다 ssthresh는 직전 cwnd의 절반이 돼요.** 다른 건 cwnd예요.

| 로스 감지 | 혼잡을 어떻게 보나 | ssthresh | cwnd | 다음 동작 |
| --- | --- | --- | --- | --- |
| Timeout | 심각한 혼잡 | 직전 cwnd / 2 | 1 MSS | 처음부터 slow start |
| Triple duplicate ACK (Reno) | 심각하지 않은 혼잡 | 직전 cwnd / 2 | 직전 cwnd / 2 | 바로 AIMD (fast recovery) |

### 6-4. 정리: "Simplified" TCP congestion control

![Simplified TCP congestion control 상태도](/assets/img/major/computer-network/2026-11-16-컴퓨터-네트워크-tcp-congestion-control/tcp-congestion-control-13.png)

지금까지 본 걸 정리하면 이래요.

- **Slow start**는 빠르게 속도를 올리려고 만들어졌어요.
- TCP는 안정적으로 동작하고 싶어서 **AIMD**로 혼잡에 대응해요. AIMD를 혼잡을 피한다고 해서 **congestion avoidance** 알고리즘이라고도 불러요.
- **Timeout**은 심각한 혼잡으로 보고 처음부터 다시 시작해요. 반면 **fast retransmit**(triple duplicate ACK)은 심각하지 않으니까 빠르게 회복하는, 즉 **fast recovery**를 해서 AIMD가 계속 돌도록 설계했어요.

강의자료는 이걸 finite state diagram(FSM)처럼 그려서 정리했어요.<br>
연결이 맺어지면 slow start에서 시작하고, cwnd > ssthresh가 되면 congestion avoidance로 넘어가요.<br>
어느 상태에서든 timeout이면 ssthresh = 1/2 window, cwnd = 1 MSS로 slow start에 돌아가고,<br>
3 duplicate ACKs면 ssthresh = 1/2 window, cwnd = ssthresh로 congestion avoidance에 들어가요.

> 💡 교재 그림에는 오류가 있어서, 강의자료 그림이 고친 버전이래요. 교수님이 "교과서 그림은 틀렸다"고 분명히 말씀하셨으니 **슬라이드 그림 기준**으로 이해하면 돼요. cwnd 단위는 MSS예요.

뒤에 이어지는 그림 4장(FSM for TCP Tahoe/Reno와 각각의 예시, 슬라이드 25~28)은 실제 Tahoe랑 Reno 동작을 그린 거예요.<br>
우리가 배운 건 단순화한 버전이고, 이 4장은 **시험에 안 나온다**고 다음 시간에 다시 확인해 주셨어요.<br>
강의자료에는 Optional 표시가 없지만 시험 범위 밖이에요. 휴 다행...

---

## Part 3. TCP fairness

혼잡 제어를 설계할 때 중요한 이슈 중 하나가 TCP와 TCP 사이, 그러니까 네트워크 flow들 사이의 **fairness(공평성)** 문제예요.

### 7-1. Fairness goal: K개가 나눠 쓰면 R/K씩

![TCP fairness: 같은 병목을 쓰면 R/K씩](/assets/img/major/computer-network/2026-11-16-컴퓨터-네트워크-tcp-congestion-control/tcp-congestion-control-14.png)

혼잡 제어의 원리에서처럼, 라우터에서 밖으로 나가는 케이블의 capacity가 R로 정해져 있다고 해 봐요.<br>
두 연결이 이 bottleneck link를 같이 쓰는데 한쪽은 많이 쓰고 한쪽은 적게 쓰면, 불공평하다고 생각할 수 있겠죠?

그럼 어떤 결과를 기대할까요?<br>
둘이 같이 쓰면 반반씩 나눠 쓰는 게 합리적이에요.<br>
순간순간은 한쪽이 더 보낼 수도 덜 보낼 수도 있지만, 적어도 평균적으로는 그렇게 되길 기대하는 거예요.<br>
강의자료는 이걸 일반화해서 이렇게 써요.

> Fairness goal: if K TCP sessions share same bottleneck link of bandwidth R, each should have average rate of R/K

### 7-2. 왜 혼잡 제어에서 fairness를 따질까

TCP는 혼잡 제어 알고리즘으로 보내는 속도를 계속 올렸다 내렸다 하잖아요.<br>
이건 flow control이랑은 다른 느낌으로 봐야 해요.

- **Flow control:** 상대가 받을 준비가 안 돼서 속도를 줄이는 거예요. 통신하는 쪽의 능력이나 목표 때문에 그러는 거니까, 이걸 두고 fair하다 아니다를 따지는 건 이상해요.
- **Congestion control:** 움직이는 건 보내는 쪽이지만, 내가 급하게 절반으로, 아니면 1 MSS로 줄인다는 건 사실상 **네트워크에 봉사하는 것**이에요. 안 하면 더 이득을 볼 수 있는데 하게 만드는 거니까요.

그러니까 적어도 구현된 알고리즘이 fair하게 동작하도록 설계돼 있는지는 따져 볼 필요가 있다는 거예요.<br>
이 질문에 답한 재밌는 분석이 바로 다음 그림이에요!

### 7-3. Q: TCP는 공평할까?

![TCP는 공평한가: AIMD는 y = x로 수렴한다](/assets/img/major/computer-network/2026-11-16-컴퓨터-네트워크-tcp-congestion-control/tcp-congestion-control-15.png)

X축은 TCP 연결 1의 throughput, Y축은 연결 2의 throughput이에요.<br>
둘이 bottleneck link를 같이 쓰고 있으니까, 각 연결의 throughput은 아무리 커져도 R을 못 넘어요.<br>
연결 1의 throughput을 x, 연결 2를 y라고 하면, 둘을 합쳐도 bottleneck capacity를 못 넘으니까 **x + y ≤ R**이에요.

x + y = R은 x절편이랑 y절편이 둘 다 R인 직선이에요. 고등학교 때 배운 거 기억나시죠? ㅎㅎ<br>
둘이 보내는 양은 이 선 아래 영역에서 조절돼요.<br>
더 늘려 봤자 실제로는 안 늘어요. 처음에 많이 보내도 라우터가 처리를 못 하면 큐에 쌓이고 버려지니까요.

**비대칭에서 출발.**<br>
어느 순간 연결 1은 많이, 연결 2는 조금 보내고 있다고 해 봐요.<br>
합이 R보다 작으니까 버퍼가 넘칠 일은 거의 없지만, 비대칭이긴 하죠.<br>
다만 이런 상태는 순간적으로 얼마든지 있을 수 있어서, 이것만 보고 fair하다 아니다를 말하긴 어려워요.

**Additive increase: (1, 1) 방향으로.**<br>
bottleneck 버퍼를 어느 정도 채운 뒤에는 TCP가 AIMD로 동작한다고 했죠?<br>
라운드마다 연결 1도 1씩, 연결 2도 1씩 늘리니까, (3, 1)이었으면 (4, 2), (5, 3)처럼 **(1, 1) 벡터를 따라** 올라가요(기울기 1).<br>
선에 닿기 전까지는 둘 다 아직 bottleneck을 다 안 채운 거니까 레이트를 올려도 문제없어요.

**Multiplicative decrease: 원점과의 중점으로.**<br>
그러다 선을 넘는 순간 버퍼가 넘치고 패킷이 날아가서, 둘 다 "어 혼잡이구나" 하고 multiplicative decrease를 해요.<br>
예를 들어 (10, 4)에서 패킷 하나만 날아가는 fast recovery 상황이라 절반으로 줄였으면 (5, 2)가 돼요.<br>
**원점이랑 그 점을 이은 선분의 중점으로 점프**하는 거예요.<br>
타임아웃이면 둘 다 (1, 1)로 다시 시작하고요. 어느 쪽이든 원점 쪽으로 보내는 양이 줄어들어요.

**결국 y = x로 수렴.**<br>
(1, 1)로 초기화하는 건 빼고 중점으로 가는 것만 보면, 절반에서 다시 (1, 1) 방향으로 올라가고, 또 중점으로 떨어지고를 반복해요.<br>
이걸 계속하면... **y = x 선으로 모여요!** 👀<br>
y = x는 두 연결의 레이트가 같다는 뜻이니까, 둘이 bottleneck link를 사이좋게 나눠 쓰고 있다는 결론이 나와요.<br>
처음엔 fair하지 않았어도 AIMD 동작 때문에 결국 fair하게 rate를 쓰게 되는 거예요. 신기하죠?

물론 여기엔 가정이 많이 붙어요.<br>
RTT가 같다고 보고, 세션 수가 고정돼 있다고 보고, slow start는 무시하고 congestion avoidance만 봐요.<br>
그래서 실제로는 이렇게 깔끔하진 않아요.<br>
그래도 <mark>이론적으로는 TCP가 fair하게 설계돼 있다고 말할 수 있다</mark>는 게 엄청 중요한 포인트예요.

> Is TCP fair? A: Yes, under idealized assumptions (same RTT, fixed number of sessions only in congestion avoidance)

### 7-4. 모든 애플리케이션이 공평해야 할까?

![UDP와 parallel TCP connections](/assets/img/major/computer-network/2026-11-16-컴퓨터-네트워크-tcp-congestion-control/tcp-congestion-control-16.png)

**Fairness and UDP.**<br>
네트워크에는 TCP만 있는 게 아니잖아요.<br>
UDP에는 혼잡 제어도 없고, 속도를 조절하는 기능 자체가 없어요.<br>
일정 속도로 보내는 프로그램을 만들어 두면 혼잡이 생겨도 UDP는 계속 이기적으로 보낼 수 있으니까, 자기 이득을 챙길 여지가 많아요.

요즘 멀티미디어 앱이 다 TCP를 안 쓰는 건 아니지만, 꽤 많은 앱이 TCP를 피하는 경향이 있대요.<br>
TCP를 쓰면 혼잡 제어에 걸려서 보내는 양이 뚝뚝 떨어질 때마다 동영상 화질도 확 떨어지거든요.<br>
동영상은 큰 데이터를 끊임없이 스트리밍해야 하니까 사람들이 엄청 불편해할 수밖에 없어요.<br>
그래서 UDP로 오디오·비디오를 일정 속도로 보내고 패킷 손실은 그냥 감수해요.<br>
그리고 혼잡 제어를 쓰는지 단속하는 **"Internet police"는 없어요.** 앱을 설계할 때 이걸 어떻게 강제할지도 이슈래요.

**Fairness, parallel TCP connections.**<br>
앞의 분석은 TCP 연결 하나랑 하나가 경쟁할 때 똑같이 나눈다는 거였어요.<br>
근데 테라바이트급 파일을 10개로 쪼개서 TCP 연결 10개로 받는 사람이랑, 같은 파일을 연결 하나로 받는 사람이 있으면 어떻게 될까요?<br>
AIMD를 똑같이 돌려도 연결 10개를 만든 사람이 10배 빠르게 받아요. 아니 이건 반칙 아닌가요..?

강의자료 예시도 같아요. rate R인 링크에 기존 연결이 9개 있을 때,

- 새 앱이 TCP 1개를 열면 R/10을 받아요.
- 새 앱이 TCP 11개를 열면 R/2를 받아요.

그래서 **연결 단위의 fairness만으로 충분한가?** 하는 이슈가 생겨요.<br>
서비스를 받는 입장에서는 사용자 단위로 fairness를 따져야 할 수도 있잖아요.

교수님은 90년대에 이런 걸 많이 겪으셨대요.<br>
서버 하나에 TCP 연결을 여러 개 만들어서 빠르게 받는다고 광고하면서 돈 벌려던 다운로드 프로그램도 실제로 있었다고 해요.<br>
요즘은 인터넷이 워낙 빨라져서 잘 안 보이고, 서비스 회사들이 서버 하나에 만들 수 있는 연결 수를 제한하는 식으로 막고 있대요.<br>
체감은 안 돼도 엄청 중요한 문제라고 하셨어요.

---

## Part 3. [Optional] 혼잡 제어 더 알아보기

> 💡 여기는 Optional 슬라이드라 **시험에 안 나와요!** 교수님도 디테일하게 이해하려고 하지 말라고 하셨으니까, 이런 게 있구나 정도로 가볍게 보고 넘어가요.

### 8-1. TCP Tahoe vs TCP Reno

TCP Tahoe를 Reno라는 구현이 패치했다고 했죠?<br>
둘의 차이는 **fast recovery를 쓰느냐**예요.

Tahoe는 fast recovery가 없어서 slow start, AIMD, 뚝 떨어져서 다시 slow start, AIMD를 계속 반복해요.<br>
Reno는 앞에서 본 것처럼 빠르게 복구하고요.<br>
강의자료에는 로스 후 cwnd가 Reno는 ssthresh + 3 (MSS), Tahoe는 1 (MSS)로 적혀 있어요. (앞의 단순화한 버전에서는 Reno의 cwnd를 ssthresh로 봤어요.)<br>
이 둘을 비교하는 걸 시험에 내는 다른 학교도 있대요.

### 8-2. TCP CUBIC

![TCP CUBIC: Wmax 근처에서만 조심스럽게](/assets/img/major/computer-network/2026-11-16-컴퓨터-네트워크-tcp-congestion-control/tcp-congestion-control-17.png)

AIMD가 좋은 건 알겠는데, 보수적이라고 했잖아요.<br>
그럼 AIMD보다 빠르게 bottleneck link를 꽉 채우면서도 로스는 안 나게 하려면 어떻게 설계해야 할까요?<br>
그 결과 중 하나가 **TCP CUBIC**이에요.

교수님이 굳이 소개하신 이유는 한국 분들이 주로 만들어서래요!<br>
지금 Colorado Boulder에 계신 하상태 교수님, 그리고 삼성에서 부사장까지 하셨던 이인종 교수님 등이 만드셨대요(슬라이드에는 Former VP of Google로 적혀 있어요).<br>
그리고 CUBIC은 **리눅스의 default 혼잡 제어 알고리즘**이에요.<br>
리눅스를 쓰고 있으면 앞에서 배운 방식이 아니라 CUBIC으로 돌아가는 게 보통이래요. 옹 그렇구나...

아이디어는 이래요.<br>
AIMD에서 절반으로 떨어졌다는 건, 거기서 로스가 있었다는 뜻이죠?<br>
버퍼가 넘치는 순간이 그 지점, 즉 **Wmax**라는 걸 안다면, 거기까지 갈 때는 좀 더 이기적으로 굴어도 되지 않을까?<br>
절반으로 줄인 직후에는 빠르게 올리다가, Wmax 근처에서는 천천히 다가가면 더 높은 레이트로 보낼 수 있다는 거예요.

Wmax까지 갔는데도 로스가 안 났다면, 다른 사람이 레이트를 줄였든 어쨌든 bottleneck 상황이 풀려서 더 올릴 수 있다는 뜻이에요.<br>
우연일 수도 있으니까 처음엔 조금 느리게 올리고, 그래도 계속 로스가 없으면 다시 빠르게 올려요.

이 모양이 바로 **3차 함수**예요!<br>
Wmax에 도달하는 시점을 K라고 하면, (K, Wmax) 근처에서는 기울기를 낮게, 거기서 멀어질수록 기울기를 높게 만들어요.<br>
지금 시간이랑 K 사이 거리의 세제곱(cube)에 따라 W를 늘린다고 해서 CUBIC이에요.<br>
이 아이디어로 대박을 터뜨렸다는 정도는 기억해 두면 좋을 것 같아요.

### 8-3. Delay-based 혼잡 제어와 BBR

![Delay-based 혼잡 제어: 파이프를 딱 찰 만큼만](/assets/img/major/computer-network/2026-11-16-컴퓨터-네트워크-tcp-congestion-control/tcp-congestion-control-18.png)

지금까지는 혼잡 제어를 **loss 중심**으로 배웠어요.<br>
로스가 났냐 안 났냐, 그리고 로스가 난 건 맞지만 빠르게 복구할 수 있는 triple duplicate ACK 상황만 봤죠.

근데 혼잡이 생기면 보이는 게 하나 더 있잖아요. 바로 지연이요!<br>
그래서 지연을 재서 혼잡 제어를 하겠다는 접근도 있어요.<br>
버퍼가 넘치지 않는 선에서 딜레이를 보고 더 보낼 수 있는지 판단하는 거예요.<br>
교수님은 이런 방식의 예로 **TCP Vegas**를 드셨어요.

강의자료의 목표는 sender에서 receiver까지의 파이프를 **"딱 찰 만큼만, 그 이상은 아니게"** 유지하는 거예요.<br>
bottleneck link는 계속 바쁘게 하되, 지연이랑 버퍼링은 높이지 않는 거죠.

- RTTmin은 관찰된 최소 RTT(혼잡 없는 경로)이고, 혼잡이 없을 때 throughput은 cwnd/RTTmin이에요.
- 잰 throughput(지난 RTT 동안 보낸 바이트 / RTTmeasured)이 이 값에 아주 가까우면 경로가 안 혼잡한 거니까 cwnd를 선형으로 늘려요.
- 한참 낮으면 경로가 혼잡한 거니까 cwnd를 선형으로 줄여요.

Vegas 자체는 Tahoe나 Reno랑 같이 돌 때 손해를 보는 등의 문제로 잘 안 쓰였대요.<br>
교수님은 구글이 이걸 발전시켜서 **BBR**이라는 혼잡 제어 알고리즘을 내놨다고 소개하셨어요.<br>
강의자료에는 BBR이 로스를 일부러 안 일으키면서 throughput은 최대로, delay는 낮게 유지하는 delay 기반 접근이고, 구글 내부 백본 네트워크에 배포됐다고 나와요.<br>
관심 있으면 한번 찾아보래용

### 8-4. Explicit congestion notification (ECN)

![ECN: 라우터가 IP 헤더에 혼잡을 표시한다](/assets/img/major/computer-network/2026-11-16-컴퓨터-네트워크-tcp-congestion-control/tcp-congestion-control-19.png)

앞에서 TCP에도 network-assisted 혼잡 제어를 만들 수 있다고 했는데, 그 대표 예가 **ECN**이에요.

- 혼잡한 라우터가 IP 헤더(ToS 필드)의 2비트를 마킹해서 혼잡을 표시해요. 마킹 정책은 네트워크 운영자가 정해요.
- 이 표시는 목적지까지 전달돼요.
- 목적지는 ACK 세그먼트의 ECE 비트를 세팅해서 송신자한테 혼잡을 알려 줘요.
- 그래서 IP(ECN 비트 마킹)랑 TCP(C, E 비트 마킹)가 둘 다 관여해요.

---

## Part 3. TCP Timers

![TCP Timers: 네 가지](/assets/img/major/computer-network/2026-11-16-컴퓨터-네트워크-tcp-congestion-control/tcp-congestion-control-20.png)

TCP 마지막 파트에 덤으로 들어간 내용이에요.<br>
디테일을 외울 필요는 없고, 슬라이드 41 정도만 잘 이해해도 시험 보는 데 문제없대요.<br>
TCP에는 타이머가 여러 개 있는데, <mark>이 4개가 있다는 건 꼭 기억하기!</mark> 객관식 문제로 내기 좋다고 하셨어요. (힌트 감사합니다 🥹)

- **Retransmission timer:** 에러 제어에서 이미 배운 재전송 타이머예요.
- **TIME-WAIT timer (2MSL timer):** 연결을 먼저 끊은 쪽(active close)은 상대 FIN을 받고 ACK를 보낸 뒤 TIME_WAIT 상태에서 2 × MSL(maximum segment lifetime) 동안 기다려요. 마지막 ACK가 손실되면 상대가 FIN을 다시 보내는데, 그때 final ACK를 다시 보낼 수 있게 하려는 거예요. TCP에 꼭 구현돼야 하는 타이머래요.
- **Keepalive timer:** 서버랑 클라이언트가 인증까지 마친 상태면, 당장 데이터를 안 보내도 연결은 웬만하면 안 끊고 싶을 수 있잖아요. 이때 연결이 살아 있는지 확인하는 메시지를 주기적으로 보내는 역할이에요.<br>보냈는데 답이 없으면 상대 컴퓨터가 죽었거나 네트워크 상태가 나쁜 거니까, 그 연결은 사실상 없다고(dead connection) 판단할 수 있어요. 강의자료 기준으로는 2시간 동안 아무 세그먼트도 못 받으면 probe를 보내고, 75초 간격 probe 10번에도 답이 없으면 연결을 끊어요.
- **Persistence timer:** flow control 때문에 생길 수 있는 **deadlock**(교착 상태)을 푸는 타이머예요. 아래에서 조금 더 볼게요.

### 9-1. Persistence timer와 deadlock

![Persistence timer: rwnd = 0에서 생기는 deadlock 풀기](/assets/img/major/computer-network/2026-11-16-컴퓨터-네트워크-tcp-congestion-control/tcp-congestion-control-21.png)

receiver가 advertised window(rwnd)를 0으로 알려 주면 sender는 데이터를 못 보내요.<br>
나중에 receiver가 "rwnd 늘었으니까 이제 보내도 돼"라는 ACK를 보냈는데, 이게 손실되면 어떻게 될까요?

- sender는 rwnd = 0인 채로 업데이트를 못 받았으니까 계속 못 보내요.
- receiver는 "난 이미 보냈으니까 끝~" 하고 기다려요.
- 데이터 없는 ACK에는 재전송 메커니즘이 없어요. 그래서 서로가 서로를 기다리는 deadlock이 돼요... 둘 다 하염없이 기다리는 거죠 ㅜㅜ

이걸 풀려고, 작은 데이터를 실어서 진짜 문제없는지 확인하는 동작이 persistence timer예요.<br>
강의자료에 따르면 sender는 rwnd가 0인 ACK를 받으면 persistence timer를 시작하고, 타이머가 끝나면 **1바이트짜리 probe 세그먼트**를 보내요.<br>
probe를 받은 receiver는 ACK를 다시 보내게 돼요.<br>
답이 없으면 타이머 값을 2배로 늘려서 다시 설정하고, 보통 60초 threshold에 닿은 뒤로는 60초마다 probe를 보낸대요.<br>
지난 학기까지는 자세히 설명하셨는데 이번 학기는 가볍게 넘어간다고 하셨어요.

---

## Part 3. 전송 계층의 진화와 QUIC

전송 계층을 엄청 자세하게 배웠는데요,<br>
TCP는 40년 넘게 쓰이면서 여러 문제점이 알려졌고, 네트워크 상황에 맞게 TCP를 최적화하려는 연구도 계속 나왔대요.

- **Long, fat pipes:** 많은 데이터를 보내야 하는 전송에서는 따로 TCP 방식을 쓰는 게 좋아요.
- **Wireless:** 무선에서는 잡음이나 이동 때문에 패킷 로스가 원래 자주 생겨요. 근데 TCP는 로스를 혼잡 시그널로 보고 설계됐으니까, 이 정보를 그대로 써도 되는지가 이슈예요.
- **Long-delay links:** 우주선끼리 통신하거나, 화성 탐사선 데이터를 받아 오거나, 요즘의 Starlink처럼 RTT가 엄청 긴 경우예요.
- **Data center networks:** 컴퓨터가 잔뜩 모인 데이터 센터는 지연에 엄청 민감해요.

한국에서 이런 걸 실제로 상용화하는 곳은 많지 않지만,<br>
구글이나 마이크로소프트 같은 곳을 목표로 하는 엔지니어라면 네트워크 분야에서 이런 이슈가 계속 나오니까 전공해 보는 것도 좋다고 하셨어요.<br>
전송 계층은 꽤 재밌는데, 많은 사람이 연구하는 만큼 어려운 분야이기도 하대요.

### 10-1. QUIC

![전송 계층의 진화와 QUIC](/assets/img/major/computer-network/2026-11-16-컴퓨터-네트워크-tcp-congestion-control/tcp-congestion-control-22.png)

**QUIC**(Quick UDP Internet Connections)은 구글이 만든 프로토콜이에요.<br>
구글은 Chrome 브라우저를 쓰면서 기존 인터넷이 너무 느리다고 보고, 데이터를 더 빠르게 줄 수 있는 전송 계층을 만들기로 했대요.<br>
TCP의 개선점들을 분석해서 넣으면 더 빠르면서 안전한 전송 계층이 된다고 보고 만든 게 QUIC이에요.<br>
강의자료 표현으로는 전송 계층의 기능을 **UDP 위의 애플리케이션 계층으로 옮긴** 거예요.

Chrome으로 구글 사이트에 들어가면 실제로 QUIC으로 통신한대요!<br>
다른 기업들도 쓰기 시작하면서 **HTTP/3**라는 이름으로 표준화됐어요.<br>
교수님 말씀으로는 전 세계 트래픽의 30% 정도가 QUIC이랑 HTTP/3로 돼 있대요. 얼마나 빨리 넘어갈지는 더 지켜봐야 한다고 하셨어요.

QUIC이 TCP보다 나은 점은 강의자료에 정리돼 있어요. 강의에서 자세히 설명하진 않으셨어요.

- 연결을 맺을 때 reliability, congestion control, authentication, encryption 상태를 1 RTT에 다 맞춰요. TCP + TLS는 handshake를 두 번 순서대로 해야 해요.
- QUIC 연결 하나 위에 여러 application-level stream을 같이 올리고, congestion control은 공통으로 써요.
- stream끼리 HOL(head-of-line) blocking이 없어요.

> 💡 **QUIC이 항상 TCP보다 빠른 건 아니에요!**<br>
> 다른 분반 교수님도 강조하셨다는데, 이름이 "quick"이라서 무조건 TCP보다 빠르다고 착각하기 쉬워요.<br>
> 그건 구글이 자기 프로토콜을 팔려고 포장한 거에 가깝고, 빠를 때도 있지만 오히려 안 좋을 때도 있대요. 이름만 보고 기대하지 말기!

---

## 요약

이번 글에서는 혼잡이 뭐고 왜 생기는지부터, TCP가 이걸 어떻게 다루고 얼마나 공평한지, 그리고 전송 계층이 어디로 가고 있는지까지 쭉 훑어봤어요.<br>
아따 길다! 그래도 다 왔어요 👏🏻👏🏻

| 단계 | 핵심 아이디어 |
| --- | --- |
| 혼잡의 정의 | 너무 많은 소스가 너무 빠르게, 신호는 지연과 손실, flow control과는 다른 문제 |
| 시나리오 1 | 무한 버퍼, throughput은 R/2가 한계, R/2 근처에서 지연 폭증 |
| 시나리오 2 | 유한 버퍼, λ'in ≥ λin, 재전송과 쓸데없는 중복이 capacity를 낭비 |
| 시나리오 3 | 멀티홉, upstream 낭비, throughput이 0으로 떨어지는 congestion collapse |
| 두 가지 접근 | TCP는 end-end(끝단이 추론), network-assisted는 라우터가 알려 줌(ECN) |
| Sliding window | rate ≈ cwnd/RTT, swnd = min(rwnd, cwnd), 이번엔 rwnd = ∞ |
| AIMD | 성공하면 RTT마다 +1 MSS, 로스면 곱하기로 감소, sawtooth |
| Slow start | cwnd = 1에서 시작, ACK마다 늘려서 RTT마다 2배 |
| ssthresh | 로스 때 직전 cwnd/2, timeout이면 cwnd = 1, 3 dup ACK면 cwnd = 절반 |
| TCP fairness | AIMD는 y = x로 수렴, 이상적인 가정에서는 fair |
| UDP·parallel TCP | UDP는 혼잡 제어 없음, 연결을 여러 개 열면 더 많이 가져감 |
| [Optional] | Tahoe vs Reno, CUBIC(리눅스 기본), delay-based·BBR, ECN |
| TCP Timers | retransmission, persistence, keepalive, TIME-WAIT(2MSL) |
| QUIC | UDP 위에 전송 기능, HTTP/3, 이름처럼 항상 빠른 건 아님 |

특히 이건 꼭 챙겨 가요!

1. TCP 혼잡 제어는 **loss 기반**이에요.
2. 속도를 바꾼다는 건 결국 **cwnd를 바꾼다**는 거예요.
3. **timeout이랑 triple duplicate ACK의 차이** (ssthresh는 둘 다 절반, cwnd만 달라요)
4. **AIMD가 왜 공평한 결과로 가는지**

Optional 부분은 시험에 안 나오니까 관심 가는 것만 찾아보면 돼요.

### 고민점

1. parallel TCP처럼 연결을 여러 개 열어서 더 가져가는 문제는 어떻게 해결하는지, 교수님이 화두만 던지셨어요. 사용자 단위 fairness를 어떻게 보장하는지는 나중에 따로 찾아볼게요.
2. 무선 네트워크처럼 로스가 원래 잦은 환경에서는 loss 기반 혼잡 제어가 어떻게 바뀌어야 할지도 궁금해요. 일단 고민점으로 놔둘게요.

### 다음 글에서 계속~

이제 전송 계층은 끝!<br>
다음 글에서는 네트워크 계층으로 내려가서 IP(Internet Protocol)를 정리해볼게용

### 참고 자료

- 컴퓨터네트워크(CSE3212) 강의자료 Week 07. TCP Congestion Control
- 컴퓨터네트워크(CSE3212) 강의자료 Evolution of Transport-layer Functionality (Transport Layer 3-102~106)
- Sangtae Ha, Injong Rhee, Lisong Xu, "CUBIC: A New TCP-friendly High-Speed TCP Variant," ACM SIGOPS OSR, 2008
- RFC 8312, CUBIC for Fast Long-Distance Networks
