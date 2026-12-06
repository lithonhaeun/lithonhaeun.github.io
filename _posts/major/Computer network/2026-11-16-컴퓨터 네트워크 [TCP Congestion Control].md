---
title : 컴퓨터 네트워크 [TCP Congestion Control]
description: "혼잡이 왜 생기는지부터 AIMD·slow start·ssthresh로 이어지는 TCP 혼잡 제어, TCP fairness, CUBIC·ECN·QUIC까지 정리해요."
---

# TCP 혼잡 제어: 혼잡의 원리부터 fairness, QUIC까지

## 들어가며

앞에서부터 계속 "혼잡 제어, 혼잡 제어"라는 말을 써 왔는데요,<br>
이번 편에는 드디어 그 **혼잡**(congestion)을 제대로 다뤄볼 거예요!

목표는 세 가지예요.<br>
혼잡이 뭔지 이해하고, 네트워크에서 혼잡이 왜 생기는지 파악하고, TCP가 이걸 풀려고 어떤 알고리즘을 품고 있는지 이해하는 것입니다!

이번 글의 흐름은 이래요.

1. **Part 1 — Principles of Congestion Control:** 혼잡의 정의, 세 가지 시나리오로 보는 혼잡의 원인과 비용, 혼잡 제어의 두 가지 접근
2. **Part 2 — TCP Congestion Control:** sliding window 다시 보기, AIMD, slow start, 둘을 잇는 ssthresh, 그리고 TCP fairness
3. **Part 3 — TCP Timers:** TCP의 네 가지 타이머와 persistence timer
4. **Part 4 — Evolution of Transport-layer Functionality:** 새로운 시나리오에 맞춘 TCP들, 그리고 QUIC

>나중에 여기서 나온 문제들은 제가 클로드한테 내달라고 부탁한것입니당

---

## Part 1. 혼잡 제어의 원리 (Principles of Congestion Control)

### 1-1. 혼잡이란 뭘까

사실 혼잡을 딱 정확하게 정의하기는 쉽지 않아요.<br>
일단 네트워크에서 혼잡이란?<br>
<span style="color:#8e1606">**네트워크가 감당할 수 없을 만큼 많은 데이터가, 여러 소스에서, 너무 빠르게 들어오는 상황**이 congestion이라고요.
</span>
> too many sources sending too much data too fast for network to handle

"많은 소스, 많은 데이터, 빠르게" 세 개가 다 맞으면 혼잡인 건 분명해요.<br>
근데 하나쯤 조금 다르다고 혼잡이 아니라고 할 수도 없어요.<br>
그래서 이 정의는 외우기보다 느낍?시다~

보내는 사람과 받는 사람이 있고 그 사이에 네트워크가 있죠?<br>
내가 보낸 데이터가 그 안에서 뭔가 막혀서 처리가 잘 안 되는 상황, 그게 혼잡이에요.

교통 네트워크를 떠올리면 쉬워요.<br>
명절에 차가 잔뜩 몰려서 가지도 못하고 계속 서 있는 상황, 우리 그걸 혼잡하다고 하잖아요.

#### ① 끝단(호스트)에서는 혼잡을 어떻게 알아챌까

![혼잡의 두 신호: 지연과 손실](/assets/img/major/computer-network/2026-11-16-컴퓨터-네트워크-tcp-congestion-control/tcp-congestion-control-1.png)

문제는 우리 대부분이 네트워크를 운영하는 사람이 아니라는 거예요.<br>
양 끝 호스트 A나 B에서 프로그램을 돌리거나 개발하는 사람이죠.<br>
그림의 호스트 A랑 B 입장에서는 중간에서 무슨 일이 벌어지는지 직접 볼 방법이 마땅치 않아요.

차 타고 가면 막히는 게 몸으로 느껴지지만, 집에 있으면 누가 알려 주지 않는 이상 거기가 막히는지 모르는 거랑 똑같아요.

그래서 어떻게 혼잡이 드러나냐? 
- **긴 지연(long delays):** 원인 4가지 이미 다뤘죠? four sources of packet delay 중에 transmission delay랑 propagation delay는 경로가 같으면 거의 안 변하고, processing delay는 그렇게 큰 값이 아니에요. 결국 **라우터 버퍼에 패킷이 쌓여서 queueing delay가 늘어난 것**이에요.
  - 주 원인 : 라우터 버퍼에서의 queueing
- **패킷 손실(packet loss):** 라우터 버퍼는 크기가 정해져 있어요. 그걸 넘으면(buffer overflow) 언젠가는 패킷이 버려질 수밖에 없어요. 그래서 ACK가 안 오는 것 자체가 혼잡의 증거가 돼요.
  - 주 원인 : 라우터의 버퍼 overflow

#### ② TCP 혼잡 제어는 loss 기반이 기본이에요

저는 long delay를 이용하는게 더 쉬울거라 이쪽으로 현업에서 쓸거 생각했지만?<br>
웃기게도 **TCP의 혼잡 제어는 packet loss 기반으로 동작하는 게 디폴트**래요!

옛날 컴퓨터는 느리고 성능도 제각각이라 딜레이로 재기가 기술적으로 힘들었을 거고,<br>
packet loss 가 더 명확한 신호였대요 Wow...<br>
어쨌든 직관적인 딜레이가 아니라 <mark>packet loss 로 푸는 게 일반적인 접근</mark>입니당.

#### ③ Flow control이랑은 다른 문제예요

![flow control과 congestion control 비교](/assets/img/major/computer-network/2026-11-16-컴퓨터-네트워크-tcp-congestion-control/tcp-congestion-control-2.png)

수신 버퍼가 넘치지 않게 하는  <mark class="pink">flow control</mark>이랑 헷갈리기 쉬운데요,<br>
혼잡 제어가 다루는 건 **중간에 있는 네트워크**에서 벌어지는 문제예요.

- **Flow control:** 한 sender가 한 receiver한테 너무 빠르게 보내요 (one sender too fast for one receiver)
- **Congestion control:** 너무 많은 sender가 너무 빠르게 보내요 (too many senders, sending too fast)

Flow control은 TCP 표준에 들어간 뒤로 수십 년 동안 사실상 안 바뀌었대요.<br>
반면에 혼잡 제어는 지금도 계속 업데이트되고 있어요.<br>
기본 알고리즘은 그대로지만, 예를 들어 딜레이가 엄청 긴 위성 네트워크가 나오면 거기 맞는 알고리즘을 새로 만들어야 하거든요.<br>
그래서 네트워크 분야의 **top-10 문제** 중 하나로 불리고, 지금도 정말 많은 사람이 연구하고 있대요.

---

### 1-2. 혼잡의 원인과 비용: 세 가지 시나리오

이제 네트워크에서 실제로 왜 혼잡이 생기는지 볼 차례예요.<br>
아주 단순한 상황부터 시작해서 조금씩 현실적으로 바꿔 가볼게요!

#### ① 시나리오 1: 버퍼가 무한한 라우터 하나

![시나리오 1: 구성, throughput, delay](/assets/img/major/computer-network/2026-11-16-컴퓨터-네트워크-tcp-congestion-control/tcp-congestion-control-3.png)

여러 사용자가 데이터를 빠르게 보내는 상황을 모델링하려고, 호스트 A와 B가 데이터를 보내는 그림을 생각해 봐요.

- 중간에 공용 라우터가 하나 있고, 버퍼는 **무한**해요 (one router, infinite buffers).
- 입력·출력 링크의 capacity는 R이에요. 라우터에서 나가는 케이블은 하나뿐이고 그 rate가 R이에요.
- 애플리케이션이 데이터를 만드는 속도를 **λin**, 받는 쪽에서 실제로 잰 throughput을 **λout**이라고 해요.
- 재전송은 일단 생각 안 해요 (no retransmissions needed).

**Throughput 관점.**<br>
A와 B가 같은 속도로, 0부터 시작해서 보내는 속도를 조금씩 올린다고 해 봐요.<br>
이론적으로는 문제없이 라우터를 지나가니까 출력도 입력에 비례해서 쭉 올라가요.<br>
(실제로 재 보면 딜레이 때문에 이론값이랑 measured throughput이 조금 다르지만, 이론적으로는 비례해용)

근데 두 호스트가 출력 링크 하나(R)를 같이 쓰고 있잖아요?<br>
그래서 <mark>R/2까지는 잘 올라가는데 그 이상은 못 올라가요.</mark><br>
더 밀어 넣어도 출력 링크가 R로 막혀 있어서 그래요. 이론적으로 깔끔하게 나눠 쓴다면 반반씩 나눠 먹는 거죠 (maximum per-connection throughput: R/2).

**Delay 관점.**<br>
실험 조건이 고정돼 있어서 propagation, transmission, processing delay는 다 정해져 있고, 결국 변하는 건 queueing delay뿐이에요.<br>
속도를 올릴수록 새 패킷이 도착했을 때 앞에 패킷이 쌓여 있을 확률이 커지는데, 이게 누적돼요.<br>
입력이 적을 땐 딜레이가 별로 안 늘다가, 중간쯤부터 갑자기 가파르게 늘고, **R/2 근처에서는 무한대에 가까워져요.**

왜 그럴까요?<br>
버퍼가 무한대라서 그래요.<br>
패킷이 버려지지 않으니 큐가 끝없이 길어질 수 있고, 아주 긴 큐가 생길 확률도 0이 아니에요. 
rate를 올릴수록 그 확률이 커져서 평균 지연이 급격히 늘어나요.

즉 **아주 이상적인 시스템에서도 혼잡은 충분히 생길 수 있고**,<br>
이렇게 늘어나는 딜레이를 보면 혼잡이 생겼다는 걸 알 수 있어요.

#### ② 시나리오 2: 버퍼가 유한하면 재전송이 생겨요

시나리오 1은 버퍼가 무한하다고 했으니까 현실적이진 않죠.<br>
무한 버퍼에서는 보내 놓기만 하면 도착은 보장되고, 시간이 엄청 걸릴 뿐이에요. 그래서 재전송도 필요 없었어요.<br>
하지만 버퍼가 유한하면 패킷이 손실되고, 보내는 쪽은 손실되거나 타임아웃된 패킷을 **재전송**할 수밖에 없어요 (sender retransmits lost, timed-out packet).

ARQ에서 배웠듯이 재전송은 전송 계층이 해요.<br>
여기서 속도를 두 가지로 나눠서 봐야 해요.

- **λin:** 애플리케이션이 보내는 원래 데이터의 속도예요. 애플리케이션 계층의 입력과 출력은 같아요 (λin = λout).
- **λ'in:** 재전송까지 포함해서 전송 계층이 실제로 내보내는 속도예요. 재전송이 더해지니까 **λ'in ≥ λin**이에요.
- 재전송에 쓰인 것 = λin - λin
![시나리오 2: λin과 λ'in, 세 가지 경우의 throughput](/assets/img/major/computer-network/2026-11-16-컴퓨터-네트워크-tcp-congestion-control/tcp-congestion-control-4.png)

**이상적인 가정 1 — perfect knowledge.**<br>
- sender는 라우터 버퍼에 자리가 있을 때만 보낸다
  - 당연히 비현실적인 가정이에요.<br>
- 재전송에 대비해서 카피는 두지만, free buffer space를 노려서 보내니까 손실이 없어요.<br>
- 그러면 시나리오 1이랑 다를 게 없어서, 입력을 늘린 만큼 출력도 R/2까지 그대로 늘어나요.
- but :  실제로는 버퍼 상황을 알 수가 없죠.

**이상적인 가정 2 — some perfect knowledge.**<br>
- 1에서는 버퍼 상태를 미리 알고 빈자리가 있을때만 보냄. 여기서는 버퍼가 찼는지 모른채 보냄
- 버퍼가 꽉 차 있으면(no buffer space!) 패킷은 router에서 버려지고, sender는 패킷이 손실됐다는 걸 알 때만 다시 보낸다
- 운 좋게 버퍼가 비어 있을 때만 전달되니까, 입력을 아무리 늘려도 출력이 그만큼 안 나오고 그래프가 꺾여요.<br>
- 결국 같은 λ'in을 넣어도 쓸모 있는 λout은 그보다 적게 나와요. 링크 capacity의 일부가 재전송에 쓰이기 때문이에요.

**현실적인 시나리오 — un-needed duplicates.**<br>
- 이상적인 가정 2에서는 버퍼가 가즏 차서 패킷이 router에서 버려진다 했는데
- 패킷이 손실되지 않았는데 queueing delay 때문에 늦게 도착하면, ACK가 제때 안 와서 타임아웃이 나요.<br>
- 그러면 첫 패킷이 이미 도착했는데도 똑같은 걸 또 보내고, 두 개가 다 전달돼요 (sender times out prematurely, sending two copies, both of which are delivered).<br>
- 상대는 이미 잘 받았는데 중복으로 보낸 거니까, 완전 낭비죠...<br>
- 그래서 throughput은 생각보다 훨씬 더 낮아져요 (필요한 재전송 + 불필요한 재전송).

정리하면, 혼잡이 생기면 재전송이 생길 수밖에 없고,<br>
그 재전송에는 진짜 손실 때문인 것도 있지만 타임아웃 때문에 생기는 중복 재전송도 있어요.<br>
이걸 혼잡의 "costs"라고 불러요.

>혼잡의 costs
>- 같은 수신 throughput을 얻으려고 더 많은 일(재전송)을 해야 해요.
>- 쓸데없는 재전송 때문에 링크가 한 패킷의 사본을 여러 개 실어 나르고, 최대로 낼 수 있는 throughput이 줄어들어요.
{:.note}

여기까지만 보면 혼잡이 그렇게 큰 문제처럼 안 보일 수도 있어요.<br>
"신뢰성 있게 보내려면 어쩔 수 없지 뭐" 하고 넘어갈 만하죠.<br>
진짜 문제는 다음 시나리오예요!

#### ③ 시나리오 3: 멀티홉(multi-hop)과 congestion collapse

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

근데 문제는 이 현상이 연쇄적으로 일어나면이에요.<br>
모두가 서로의 두 번째 홉을 눌러 버리는 구조라서, 결국 4개 호스트 전부 두 번째 라우터에서 throughput이 0에 가까워지고 실제 출력 throughput도 0에 가까워져요.<br>
그래프로 보면 처음엔 조금씩 올라가다가, 어느 순간 꺾이고, R/2쯤에서는 오히려 바닥을 쳐요. 약간 OS에서 무한 대기 느낌?

 <mark class="mint">이렇게 혼잡 때문에 성능이 조금 떨어지는 정도가 아니라 서로 데이터를 못 보내는 상황을</mark>  <mark class="pink"><strong>congestion collapse</strong></mark>라고 해요.<br>
혼잡으로 멸망했다는, 아주 극단적인 표현이져.

- 시나리오 2와 다른점 :
  - 시나리오 2는 라우터가 하나뿐이라 손실의 비용이 그 라우터 안에서 끝났어요.
  - 여기서는 D의 패킷이 위쪽 라우터에서 버려지면, 이미 지나온 왼쪽 라우터의 링크와 버퍼를 쓴 게 전부 헛수고가 돼요.
  - 멀티홉이라 손실의 비용이 앞 홉까지 거슬러 올라가요. (upstream 낭비)

#### ④ Insights: 지금까지 정리

![img.png](/assets/img/major/computer-network/2026-11-16-컴퓨터-네트워크-tcp-congestion-control/tcp-congestion-control-23.png)

1. throughput은 capacity를 절대 못 넘어요. 
   - 원인 : 링크를 flow 2개가 같이 쓰니, 공평하게 나누면 한 flow 몫은 R/2예요.
   - 결과 : λin이 R/2를 넘으면 더 넣어도 λout은 R/2에서 멈춰요.
2. capacity에 가까워질수록 delay가 커져요. 
   - 원인 : 버퍼가 무한하면 패킷이 버려지지 않고 끝없이 줄을 설 수 있어요.
   - 결과 : R/2에 가까워지면 큐가 길어지는 효과가 쌓이면서 지연이 급격히 치솟아요
3. loss랑 재전송은 유효 throughput을 줄여요. 
   - 원인 : TCP는 신뢰성을 지켜야 하니 버려진 패킷을 다시 보내야 해요
   - 결과 : 낭비 발생
4. 쓸데없는 중복은 유효 throughput을 더 줄여요. 
   - 원인 : 늦게 온 패킷을 손실로 착각해서 똑같은 걸 두 번 보내요
   - 결과 : 필요한 재전송에 더해, 쓸모없는 중복 사본까지 링크를 차지
5. downstream에서 손실된 패킷 때문에 upstream의 전송 capacity랑 버퍼링이 낭비돼요.
   -  원인 : 멀티홉에서는 패킷이 라우터 여러 개를 거쳐요. 그래서 뒷 구간에서 패킷이 버려질수도 있어요.
   - 결과 : 버려진 패킷이 앞 구간에서 쓴 링크 시간과 버퍼 자리가 전부 헛수고가 돼요.


> 💡 **원인이랑 결과를 헷갈리지 말기!**<br>
> 혼잡이 생겨서 딜레이가 길어지는 거지, 딜레이가 길어져서 혼잡이 생기는 게 아니에요.

---

### 1-3. 혼잡 제어의 두 가지 접근

이제 혼잡이 뭐고, 네트워크 참여자들의 어떤 행동 때문에 생기는지 알았어요.<br>
그럼 이걸 제어하는 기술이 필요하겠죠? 크게 두 가지 접근이 있어요.

1.  <mark class="pink">End-end congestion control (종단간 혼잡 제어)</mark>
2.  <mark class="pink">Network-assisted congestion control</mark>

이랍니다~

![end-end와 network-assisted 혼잡 제어](/assets/img/major/computer-network/2026-11-16-컴퓨터-네트워크-tcp-congestion-control/tcp-congestion-control-6.png)

#### ① End-end congestion control (종단간 혼잡 제어)

**TCP가 쓰는 방식**이에요!<br>
네트워크는 가만히 있고 양 끝 호스트가 스스로 알아낸 정보만으로, 또는 둘 사이 연결로 정보를 맞춰 가면서 혼잡 상황을 추론해요.
그리고 그걸 바탕으로 혼잡에 대응하는 제어 알고리즘을 돌려요.

정해진 알고리즘으로 "이건 혼잡에 가까운 상황이니까 이렇게 처리할게"라는 설계를 TCP가 한다는 뜻이에요.

#### ② Network-assisted congestion control

**네트워크가 혼잡이 생겼다는 걸 직접 알려 주는** 방법입니다.<br>
라우터가 혼잡한 라우터를 지나가는 flow의 송신·수신 호스트에게 직접(direct) 피드백을 줘요.<br>
"어이 여기는 혼잡하니 다른곳으로 보내~"<br>
혼잡 정도를 알려 줄 수도 있고, 보낼 속도를 직접 정해 줄 수도 있어요


문제는 라우터가 엄청 많고, 각 TCP가 자기 데이터가 어느 경로로 흘러가는지 알 권한도 보통 없다는 거예요.<br>
그래서 만들기도 쉽지 않고 scalability 면(스케일 조정)에서도 쉽지 않아요.<br>

예시로는 TCP ECN, ATM, DECbit 프로토콜 이 있답니다

두 방식을 짝지어서 기억해 두면 편해요.<br>
네트워크는 가만히 있고 끝단이 추론하면 end-end, 라우터가 직접 알려 주면 network-assisted예요.

---

## Part 2. TCP의 혼잡 제어 (TCP Congestion Control)

지금까지는 혼잡이랑 혼잡 제어에 대한 일반론이었어요.<br>
이제 TCP가 실제로 어떻게 동작하는지 넘어가볼까요? 

### 2-1. TCP sliding window 다시 보기

![sender sequence number space와 cwnd](/assets/img/major/computer-network/2026-11-16-컴퓨터-네트워크-tcp-congestion-control/tcp-congestion-control-7.png)

TCP sliding window에서 배운 걸 다시 가져와 볼게요.<br>
TCP가 데이터를 보내는 양은 send window로 제한돼요.<br>
sender는 보냈지만 아직 ACK를 못 받은(in-flight) 데이터가 cwnd를 넘지 않게 해요.

> LastByteSent − LastByteAcked < cwnd

cwnd만큼 보내고, RTT 동안 ACK를 기다렸다가, 또 보내는 거예요.

$$\text{TCP rate} \approx \frac{\text{cwnd}}{\text{RTT}} \ \text{bytes/sec}$$

stop-and-wait에서 pipelining으로 넘어가는 과정을 떠올리면 납득이 돼요.<br>
cwnd가 1이면 하나 보내고 ACK 받는 데 한 RTT가 걸리고, 그동안 보낸 양은 세그먼트 1개예요. 그러니까 레이트는 1 세그먼트/RTT죠.<br>
윈도를 늘리면 ACK가 여러 개 오는데, 이걸 하나로 퉁쳐서 보면 한 RTT 동안 cwnd개의 세그먼트를 채워서 보내는 거예요.<br>
그래서 어느 정도 크기까지는 위 공식처럼 cwnd/RTT가 돼요.

cwnd는 관찰한 네트워크 혼잡에 맞춰서 계속 조절돼요.<br>
이게 바로 TCP 혼잡 제어의 구현이랍니당!

>TCP 혼잡 제어 = cwnd를 언제 늘리고 언제 줄일지 정하는 규칙이에요. 혼잡이 보이면 cwnd를 줄여서 rate를 낮추고, 괜찮으면 cwnd를 늘려서 rate를 높여요.
{:.note}

**swnd = min(rwnd, cwnd).**<br>
앞에서 send window 크기 swnd는 min(rwnd, cwnd)라고 했죠?<br>
이번 파트에서는 수신 버퍼가 충분히 커서 advertised window(rwnd)가 무한대라고 가정해요.<br>
그러면 swnd = cwnd가 되고, flow control 영향은 빼고 분석할 수 있어요.<br>
그리고 다른곳은 cwnd를 byte가 아니라 **MSS 단위**(세그먼트 개수)로 쓰는 경우도 존재합니당.

---

### 2-2. AIMD: Additive Increase, Multiplicative Decrease

아쉽게도 TCP 혼잡 제어는 알고리즘 하나로 끝나지 않고, **여러 알고리즘이 섞여서 동작**해요.<br>
그래서 하나하나 기억하고, 그게 어떻게 합쳐지는지 정확하게 아는 게 진짜 중요해요.<br>
첫 번째가 AIMD<br>
두 번째가 Slow start<br>
마지막으로 ssthresh 
<br>가 있습니다!

일단 AIMD 부터 차근차근 가보자구요.

#### ① 기본 아이디어

sender는 packet loss (혼잡)가 나기 전까지 보내는 속도를 올리고, 로스가 나면 속도를 낮춰요.<br>
TCP 속도는 결국 cwnd/RTT라고 했으니까, <mark>속도를 올린다는 건 결국 cwnd를 늘린다는 말이랑 같아요.</mark>

- **Additive Increase:** 전송에 성공하면, 즉 혼잡이 없다고 보면, 로스가 감지될 때까지 매 RTT마다 cwnd를 1 MSS씩 **더해서** 늘려요.
- **Multiplicative Decrease:** 패킷 로스가 나면 혼잡으로 보고, cwnd를 **절반으로** 확 줄여요. 로스가 날 때마다 절반으로 썰어버립니다.

AIMD는 혼잡을 피해 가며 조심스럽게 운영한다고 해서 congestion avoidance라고도 불러요.<br>
뒤 그림에서도 이 이름이 나오니까 같은 거라고 기억해 둬요.

두 동작의 느낌 차이를 꼭 잡아야 해요.<br>
Additive increase는 RTT마다 일정한 값만 올리니까 **엄청 보수적**이에요.<br>
지난 라운드에 패킷 3~4개를 bottleneck link에 채워 넣어서 손실 없이 성공했으면, "1개 정도는 더 넣어도 버퍼에 큰 문제 없겠지?" 하고 하나를 덧붙여서 보내는 식이에요.<br>
반대로 multiplicative decrease는 **아주 급하게** 줄여서 혼잡을 빨리 풀려는 동작이에요.<br>
절반으로 줄일 수도 있고, 아예 1 MSS부터 다시 시작할 수도 있어요.

#### ② Sawtooth behavior : 톱날모양

![AIMD와 sawtooth behavior](/assets/img/major/computer-network/2026-11-16-컴퓨터-네트워크-tcp-congestion-control/tcp-congestion-control-8.png)

이 알고리즘을 시간에 따라 보면, 처음 Additive increase로 일정한 값을 더하니까 기울기가 일정한 직선으로 올라가요.<br>
그러다 혼잡으로 Multiplicative 으로 갑자기 절반으로 뚝 떨어지고, 다시 성공하면 올라가고, 또 떨어지고를 반복해요.<br>
톱날처럼 생겨서 **sawtooth behavior**라고 불러요. 

이 동작은 **매 RTT마다** 일어나요.<br>
sender는 ACK로만 혼잡 여부를 알 수 있고, ACK가 돌아오는 데 1 RTT가 걸려요. 그래서 cwnd 조절도 RTT마다 한 번 일어나요.

#### ③ Additive increase를 그림으로 보면

![img_1.png](/assets/img/major/computer-network/2026-11-16-컴퓨터-네트워크-tcp-congestion-control/tcp-congestion-control-24.png)!

cwnd가 4라고 해 볼게요.<br>
그림의 숫자는 byte가 아니라 **MSS 기준 세그먼트 개수**예요.<br>
이론 분석에서는 보통 MSS 단위를 쓰니까, 세그먼트 개수로 생각하는 게 훨씬 편해요.

cwnd = 4면 세그먼트 4개가 가고, delayed ACK가 없다고 보면 ACK가 하나씩 돌아와요.<br>
네 번째 ACK까지 오는 걸 한 RTT로 봐요.<br>
ACK가 잘 올 때마다 4 → 5 → 6 → 7처럼 하나씩 늘리는 것, 이게 additive increase예요.

#### ④ Multiplicative decrease: Tahoe와 Reno

![TCP Tahoe와 TCP Reno의 multiplicative decrease](/assets/img/major/computer-network/2026-11-16-컴퓨터-네트워크-tcp-congestion-control/tcp-congestion-control-10.png)

Multiplicative decrease는 loss를 어떻게 알았느냐에 따라 두 갈래예요

**1. Triple duplicate ACK → 절반으로 (TCP Reno).**<br>
상수를 곱해서 줄이는 방법, 즉 cwnd에 1/2을 곱하는 거예요.<br>
triple duplicate ACK는 fast retransmit 상황이에요. 같은 ACK가 3번 더 왔다는 건 빠진 packet 뒤로 3개가 더 도착했다는 뜻이에요. 네트워크가 아직 packet을 잘 실어 나르고 있다는 증거예요. → 하나만 잠깐 넘친 거라고 보고 절반만 줄여요.

**2. Timeout → 1 MSS로 (TCP Tahoe, 디폴트).**<br>
디폴트는 타임아웃으로 loss를 감지하면 cwnd를 1 MSS로 떨어뜨리는 거예요. 지금 cwnd로 나눠 버리는 셈이죠.<br>
속도는 갑자기 확 떨어지지만, 모두가 보내는 양을 팍 줄이니까 네트워크 혼잡은 바로 풀릴 수 있어요.<br>
아주 보수적인 접근이에요.

여기서도 **loss 기준**이라는 걸 기억해요!<br>
혼잡의 결과로 지연도 생기고 loss도 생기지만,  <mark class="pink">TCP는 loss를 기준으로 설계돼 있고 지연은 전혀 안 봐요.</mark>

#### ⑤ Why AIMD?

얼핏 보면 "괜찮을 땐 천천히 올리고 혼잡하면 확 떨어뜨린다" 정도라 별로 대단해 보이진 않죠?<br>
근데 AIMD는 이론적으로 **엄청 좋은 분산 알고리즘**이에요.<br>
비동기로 동작하는 분산 알고리즘(a distributed, asynchronous algorithm)인데, 네트워크 전체에서 다들 다른 속도로 보내고 있어도 혼잡이 생기면 대응해서 정상 상태로 돌아가는 성질이 수학적으로 증명돼 있어요.

- 혼잡한 flow들의 속도를 네트워크 전체에서 최적화해요.
- 바람직한 안정성(stability)을 가져요.

그래서 TCP의 기본 알고리즘으로 쓰여요.

**Q. AIMD는 공평하지 않은 알고리즘 아닌가요?**<br>
그렇게 생각할 수도 있지만, AIMD로 돌리면 결국 fair한(공평한) 결과로 간다는 게 증명돼 있대요.<br>
아주 중요한 이슈라서 뒤의 TCP fairness에서 그림으로 확인해볼게요!

---

### 2-3. TCP slow start

두 번째 알고리즘은 **slow start**예요.<br>
이름 때문에 천천히 보내는 줄 알기 쉬운데, 실제로는 **처음에만 느리고 엄청 빠르게 속도를 올리는** 알고리즘이랍니다~
연결이 시작되면 첫 로스가 나기 전까지 속도를 지수적으로 올려요.

- 처음엔 cwnd = 1 MSS에서 시작해요 (initially cwnd = 1 MSS).
- 매 RTT마다 cwnd를 2배로 늘립니다
- ACK를 하나 받으면 cwnd가 2, 두 개에 대한 ACK를 받으면 4, 한 라운드 더 지나면 8이 돼요.

![slow start: 1, 2, 4, 8과 AIMD 비교](/assets/img/major/computer-network/2026-11-16-컴퓨터-네트워크-tcp-congestion-control/tcp-congestion-control-11.png)

실제 구현은 **ACK가 확인해 준, 이번에 새로 전송이 끝난 데이터 크기만큼 cwnd를 늘리는 것**이에요(done by incrementing cwnd for every ACK received).<br>
그 결과 1 → 2 → 4 → 8처럼 라운드(RTT)마다 2배씩 늘어나요(double cwnd every RTT).<br>

AIMD와 의 차이점은 뭘까요? 바로 AIMD는 덧셈증가로 RTT마다 +1 이라 느리게 증가하지만 
slow start는 지수적으로 늘어나겠죵

> summary: initial rate is slow, but ramps up exponentially fast

아 그럼 언제 멈추냐?
<br>
2배씩 늘리면 금방 버퍼가 넘쳐 loss가 나서, 첫 loss가 나면 slow start를 멈추고, 그 다음부터는
AIMD로 바꿔 진행합니다

 근데 매번 loss날때까지 진행하다가 AIMD로 바꾸면 현실에서는 loss발생된 규모가 크겠죠?
<br> 그래서 이제는 "이쯤에서 미리 AIMD로 바꾸자"는 져준값이 필요합니다. 다음으로 가보시져

---

### 2-4. Slow start에서 congestion avoidance로

실제 TCP에서는 slow start랑 AIMD가 **합쳐져서** 동작해요.<br>
처음엔 cwnd가 작으니까 slow start로 빠르게 레이트를 올리고, 어떤 선을 넘으면 AIMD로 바꿔요.

#### ① ssthresh: 알고리즘을 바꾸는 기준점

그 기준이 **slow start threshold**(ssthresh)라는 변수예요.<br>
이 값은 계속 바뀌어요.

- cwnd <  <mark class="pink">ssthresh</mark> 이면 **slow start** (지수 증가)
- cwnd ≥  <mark class="pink">ssthresh</mark> 이면 **AIMD** (선형 증가)
- 로스가 나면 ssthresh는 **로스 직전 cwnd의 1/2**로 정해져요

아까 위에서 slow start로 가다가 AIMD로 바꾸어 동작한다 했잖아요
 <mark class="mint"><br>cwnd가 timeout 직전 값의 1/2에 도달했을때 AIMD로 바꿉니다</mark>

ssthresh는 이렇게 이해하면 돼요.<br>
정확한 추정치는 아니지만, **bottleneck link 버퍼를 채우는 데 큰 무리가 없을 거라고 TCP가 기억해 두는 기준값**이에요.<br>
그래서 거기까지는 빠르게 올려도 괜찮다고 보는 거죠.<br>
근데 loss가 났다는 건 이 기준값을 고쳐야 한다는 뜻이에요.<br>
그래서 loss가 나면 cwnd만 줄이는 게 아니라 <mark>ssthresh도 같이 줄인다</mark>는 걸 꼭 기억해요!

#### ② 그림 예시: ssthresh = 16에서 시작

![ssthresh = 16에서 시작한 cwnd의 변화](/assets/img/major/computer-network/2026-11-16-컴퓨터-네트워크-tcp-congestion-control/tcp-congestion-control-12.png)

1. **Slow start.** 1 → 2 → 4 → 8 → 16까지 올라가요.
2. **AIMD(additive increase).** 16에 닿은 뒤로는 16 → 17 → 18 → 19 → 20. 라운드(RTT)마다 로스 없이 ACK가 잘 왔다는 뜻이에요.
3. **Timeout 발생 (cwnd = 20).** 재전송은 안에서 알아서 처리하고, 동시에 cwnd를 **1 MSS**로 낮춰요. ssthresh는 그때 cwnd의 절반인 **10**이 돼요.
4. **다시 slow start.** 1 → 2 → 4 → 8, 그리고 10까지 올라간 다음 AIMD가 동작해서 11 → 12.
5. **Triple duplicate ACK 발생 (cwnd = 12).** fast recovery 패치(TCP Reno)가 있으면 cwnd를 절반인 **6**으로 줄이고, ssthresh도 6이 돼요. 그래서 slow start 없이 바로 AIMD로 6 → 7 → 8.

#### ③ Timeout vs Triple duplicate ACK

여기 정말 정확하게 기억해야 해요.<br>
**둘 다 ssthresh는 직전 cwnd의 절반이 돼요.** 다른 건 cwnd예요.

| loss 감지                     | 혼잡을 어떻게 보나 | ssthresh | cwnd | 다음 동작 |
|-----------------------------| --- | --- | --- | --- |
| Timeout                     | 심각한 혼잡 | 직전 cwnd / 2 | 1 MSS | 처음부터 slow start |
| Triple duplicate ACK (Reno) | 심각하지 않은 혼잡 | 직전 cwnd / 2 | 직전 cwnd / 2 | 바로 AIMD (fast recovery) |


이런건 문제로 풀어봐야 머리속에 박히겠죠?

{% include quiz-ssthresh.html %}

> 💡 제가 처음에 헷갈렸던 건 2번이에요. 새 ssthresh는 **원래 ssthresh의 절반이 아니라, loss가 난 순간 cwnd의 절반**이에요.
> <br> 처음 넣어 둔 8은 시작용 임시값이라 loss가 나면 그냥 덮어써져요.

#### ④ 정리: "Simplified" TCP congestion control

![Simplified TCP congestion control 상태도](/assets/img/major/computer-network/2026-11-16-컴퓨터-네트워크-tcp-congestion-control/tcp-congestion-control-13.png)

지금까지 본 걸 정리하면 이래요.

- **Slow start**는 빠르게 속도를 올리려고 만들어졌어요.
- TCP는 안정적으로 동작하고 싶어서 **AIMD**로 혼잡에 대응해요. AIMD를 혼잡을 피한다고 해서 **congestion avoidance** 알고리즘이라고도 불러요.
- **Timeout**은 심각한 혼잡으로 보고 처음부터 다시 시작해요. 반면 **fast retransmit**(triple duplicate ACK)은 심각하지 않으니까 빠르게 회복하는, 즉 **fast recovery**를 해서 AIMD가 계속 돌도록 설계했어요.

---

### 2-5. TCP fairness

혼잡 제어를 설계할 때 중요한 이슈 중 하나가 TCP와 TCP 사이, 그러니까 네트워크 flow들 사이의 **fairness(공평성)** 문제예요.

#### ① Fairness goal: K개가 나눠 쓰면 R/K씩

![TCP fairness: 같은 병목을 쓰면 R/K씩](/assets/img/major/computer-network/2026-11-16-컴퓨터-네트워크-tcp-congestion-control/tcp-congestion-control-14.png)

혼잡 제어의 원리에서처럼, 라우터에서 밖으로 나가는 케이블의 capacity가 R로 정해져 있다고 해 봐요.<br>
두 연결이 이 bottleneck link를 같이 쓰는데 한쪽은 많이 쓰고 한쪽은 적게 쓰면, 불공평하다고 생각할 수 있겠죠?


> Fairness goal: if K TCP sessions share same bottleneck link of bandwidth R, each should have average rate of R/K

#### ② 왜 혼잡 제어에서 fairness를 따질까

TCP는 혼잡 제어 알고리즘으로 보내는 속도를 계속 올렸다 내렸다 하잖아요.<br>
이건 flow control이랑은 다른 느낌으로 봐야 해요.

- **Flow control:** 상대가 받을 준비가 안 돼서 속도를 줄이는 거예요. 통신하는 쪽의 능력이나 목표 때문에 그러는 거니까, 이걸 두고 fair하다 아니다를 따지는 건 이상해요.
- **Congestion control:** 움직이는 건 보내는 쪽이지만, 사실상 네트워크를 위해 양보하는 것이에요. loss가 났을 때 절반이나 1 MSS로 줄이지 않으면 나는 더 이득을 볼 수 있거든요. 그런데도 다 같이 줄이자고 약속한 규칙이에요.

그러니까 적어도 구현된 알고리즘이 fair하게 동작하도록 설계돼 있는지는 따져 볼 필요가 있다는 거예요.<br>
이 질문에 답한 재밌는 분석이 바로 다음 그림이에요!

#### ③ Q: TCP는 공평할까?

![TCP는 공평한가: AIMD는 y = x로 수렴한다](/assets/img/major/computer-network/2026-11-16-컴퓨터-네트워크-tcp-congestion-control/tcp-congestion-control-15.png)

X축은 TCP 연결 1의 throughput, Y축은 연결 2의 throughput이에요.<br>
둘이 bottleneck link를 같이 쓰고 있으니까, 각 연결의 throughput은 아무리 커져도 R을 못 넘어요.<br>
연결 1의 throughput을 x, 연결 2를 y라고 하면, 둘을 합쳐도 bottleneck capacity를 못 넘으니까 **x + y ≤ R**이에요.

x + y = R은 x절편이랑 y절편이 둘 다 R인 직선이에요. (학창시절에 저걸 배웠을때가 좋았지,,,크흡)<br>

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
처음엔 fair하지 않았어도 AIMD 동작 때문에 결국 이론적으로는 TCP가 공평하게 설계돼 있다는 결론이에요.

> Is TCP fair? A: Yes, under idealized assumptions (same RTT, fixed number of sessions only in congestion avoidance)

#### ④ 모든 애플리케이션이 공평해야 할까?

![UDP와 parallel TCP connections](/assets/img/major/computer-network/2026-11-16-컴퓨터-네트워크-tcp-congestion-control/tcp-congestion-control-16.png)

 <mark class="mint"><strong>Fairness and UDP(규칙을 아예 안따르는 경우).</strong></mark><br>
- TCP는 loss가 나면 자기 속도를 절반이나 1로 줄여요. 네트워크를 위해 양보하는 거예요. 
- UDP에는 혼잡 제어가 없어요. 혼잡이 생겨도 정해 둔 속도로 계속 보내요. 
- 그래서 같은 병목을 TCP와 UDP가 같이 쓰면 이렇게 돼요. 
  - loss 발생 → TCP만 줄여요 → 빈자리를 UDP가 차지해요 → TCP는 또 줄여요 … 
  - 결국 착하게 규칙을 지킨 TCP만 손해를 봐요. 
- 멀티미디어가 UDP를 쓰는 이유: 영상 통화나 스트리밍은 늦게 오는 것보다 조금 빠지는 게 낫다고 봐요. 화면이 몇 픽셀 깨지는 건 참을 만하지만, 혼잡 제어 때문에 갑자기 끊기는 건 못 참거든요. 
- 그런데 이걸 막을 "Internet police" 는 없어요. 혼잡 제어는 법이 아니라 각자 지키는 약속이라서, 앱 개발자가 안 지켜도 강제할 방법이 없어요.
  

 <mark class="mint"><strong>Fairness, parallel TCP connections.(규칙은 지키는데
 머릿수로 이기는 경우)</strong></mark><br>
  앞의 분석은 TCP 연결 하나랑 하나가 경쟁할 때 똑같이 나눈다는 거였어요.<br>
  근데 테라바이트급 파일을 10개로 쪼개서 TCP 연결 10개로 받는 사람이랑,
 같은 파일을 연결 하나로 받는 사람이 있으면 어떻게 될까요?<br> 당욘히
  AIMD를 똑같이 돌려도 연결 10개를 만든 사람이 10배 빠르게 받아요. 

아래 예시도 같아요. rate R인 링크에 기존 연결이 9개 있을 때,

- 새 앱이 TCP 1개를 열면 R/10을 받아요.
- 새 앱이 TCP 11개를 열면 R/2를 받아요.

>- 모든 연결이 AIMD를 성실히 지키니까 규칙 위반은 아니에요. 그런데도 결과는 불공평해요.
>- 그래서 연결 단위 공평성만으로 충분한지, 사용자 단위 공평성이 필요한 건 아닌지가 문제가 돼요.
{:.note}

그래서 <mark class="pink"> <strong>연결 단위의 fairness만으로 충분한가?</strong></mark> 하는 이슈가 생겨요.<br>
서비스를 받는 입장에서는 사용자 단위로 fairness를 따져야 할 수도 있잖아요.

>즉, TCP 혼잡 제어는 모두가 약속을 지킨다는 전제 위에서만 공평해요. UDP처럼 약속을 안 지키거나, parallel TCP처럼 약속의 빈틈을 이용하면 공평성이 깨져요. 
> 그리고 그걸 강제할 수단은 네트워크에 없어요.
{:.warn}

---

## Part 3. TCP 타이머 (TCP Timers)

### 3-1. TCP의 네 가지 타이머

![TCP Timers: 네 가지](/assets/img/major/computer-network/2026-11-16-컴퓨터-네트워크-tcp-congestion-control/tcp-congestion-control-20.png)

개념을 잘 알아봅시다!<br>
TCP에는 타이머가 여러 개 있는데, <mark>이 4개가 있다는 건 꼭 기억하기!</mark> 

- <mark class="pink"><strong>Retransmission timer:</strong></mark> 에러 제어에서 이미 배운 재전송 타이머예요.
- <mark class="pink"><strong>TIME-WAIT timer (2MSL timer):</strong></mark>
  - 한쪽이 먼저 연결을 끊고(active close) 곧이어 상대의 FIN이 도착하면, ACK를 보내고 TIME_WAIT 상태로 바꾼 뒤 2 × MSL(Maximum Segment Lifetime, 세그먼트 최대 수명) 타이머를 걸어요. 
  - 그래야 마지막 ACK가 손실됐을 때 다시 보낼 수 있어요. ACK가 손실되면 상대는 타임아웃이 나서 마지막 FIN을 재전송하거든요.
- <mark class="pink"><strong>Keepalive timer:</strong></mark> 
  - 죽은 연결을 찾아내기 위한 타이머예요. 오래 놀고 있는 연결도 시스템 자원을 잡아먹거든요!
  - 서버가 클라이언트로부터 2시간 동안 아무 세그먼트도 못 받으면 probe 세그먼트를 보내요. 
  - probe를 10번(각각 75초 간격) 보내도 응답이 없으면 연결을 끊어요.
- <mark class="pink"><strong>Persistence timer:</strong></mark> flow control 때문에 생길 수 있는 **deadlock**(교착 상태)을 푸는 타이머예요. 아래에서 조금 더 볼게요.

### 3-2. Persistence timer와 deadlock

![Persistence timer: rwnd = 0에서 생기는 deadlock 풀기](/assets/img/major/computer-network/2026-11-16-컴퓨터-네트워크-tcp-congestion-control/tcp-congestion-control-21.png)

receiver가 advertised window(rwnd)를 0으로 알려 주면 sender는 데이터를 못 보내요.<br>
나중에 receiver가 "rwnd 늘었으니까 이제 보내도 돼"라는 ACK를 보냈는데, 이게 손실되면 어떻게 될까요?

- sender는 rwnd = 0인 채로 업데이트를 못 받았으니까 계속 못 보내요.
- receiver는 "난 이미 보냈으니까 끝~" 하고 기다려요.
- 데이터 없는 ACK에는 재전송 메커니즘이 없어요. 그래서 서로가 서로를 기다리는 deadlock이 돼요... 둘 다 하염없이 기다리는 거죠 ㅜㅜ

이걸 풀려고, 작은 데이터를 실어서 진짜 문제없는지 확인하는 동작이 persistence timer예요.<br>

sender는 rwnd가 0인 ACK를 받으면 persistence timer를 시작하고, 타이머가 끝나면 **1바이트짜리 probe 세그먼트**를 보내요.<br>
probe를 받은 receiver는 ACK를 다시 보내게 돼요.<br>
답이 없으면 타이머 값을 2배로 늘려서 다시 설정하고, 보통 60초 threshold에 닿은 뒤로는 60초마다 probe를 보낸답니당

>**Part 2와 헷갈리지 않기** 
> <br>여기서 sender를 멈추게 한 건 rwnd(flow control)예요. cwnd(혼잡 제어)가 아니에요. 2-1에서 본 대로 sender가 실제로 쓰는 window는 min(rwnd, cwnd)예요. 그래서 cwnd가 아무리 커도 rwnd가 0이면 하나도 못 보내요
{:.warn}

---

## Part 4. 전송 계층의 진화 (Evolution of Transport-layer Functionality)

### 4-1. 40년 동안 쓰인 TCP, 그리고 새로운 시나리오들

전송 계층을 엄청 자세하게 배웠는데요,<br>
TCP는 40년 넘게 쓰이면서 여러 문제점이 알려졌고, 네트워크 상황에 맞게 TCP를 최적화하려는 연구도 계속 나왔대요.

| 시나리오 | 어려운 점 | 설명 |
| --- | --- | --- |
| **Long, fat pipes** (대용량 데이터 전송) | 전송 중인(in flight) packet이 아주 많아요. loss가 나면 파이프라인이 멈춰 버려요 | 많은 데이터를 보내야 하는 전송에서는 따로 TCP 방식을 쓰는 게 좋아요 |
| **Wireless networks** (무선 네트워크) | 잡음이 많은 무선 링크나 이동 때문에 loss가 생겨요. TCP는 이걸 혼잡 때문에 생긴 loss로 취급해요 | 무선에서는 원래 packet loss가 자주 생겨요. 근데 TCP는 loss를 혼잡 시그널로 보고 설계됐으니까, 이 정보를 그대로 써도 되는지가 이슈예요 |
| **Long-delay links** (지연이 긴 링크) | RTT가 극단적으로 길어요 | 우주선끼리 통신하거나, 화성 탐사선 데이터를 받아 오거나, 요즘의 Starlink처럼 RTT가 엄청 긴 경우예요 |
| **Data center networks** (데이터 센터 네트워크) | 지연(latency)에 민감해요 | 컴퓨터가 잔뜩 모인 데이터 센터는 지연에 엄청 민감해요 |
| **Background traffic flows** (백그라운드 트래픽) | 우선순위가 낮은 "백그라운드" TCP flow예요 | 백업이나 업데이트처럼 급하지 않은 트래픽은 남는 대역폭만 조용히 쓰는 게 좋아요 |

>wireless networks에서 예를 들어 무선 링크가 100 Mbps이고 아무도 안 쓰고 있어도, 잡음 때문에 가끔 packet이 깨지면 TCP는 그때마다 cwnd를 반토막 내요. 그래서 회선은 남아도는데 속도는 한참 낮게 유지돼요.
{:.tip}

>새 흐름은 전송 기능을 UDP 위 애플리케이션 계층으로 옮기는 것이에요. 대표가 QUIC(HTTP/3)예요

### 4-2. QUIC: Quick UDP Internet Connections

![전송 계층의 진화와 QUIC](/assets/img/major/computer-network/2026-11-16-컴퓨터-네트워크-tcp-congestion-control/tcp-congestion-control-22.png)

 <mark class="pink"><strong>QUIC</strong>(Quick UDP Internet Connections)</mark>은 구글이 만든 프로토콜이에요.<br>
구글은 Chrome 브라우저를 쓰면서 기존 인터넷이 너무 느리다고 보고, 데이터를 더 빠르
 게 줄 수 있는 전송 계층을 만들기로 했어요.<br>
TCP의 개선점들을 분석해서 넣으면 더 빠르면서 안전한 전송 계층이 된다고 보고 만든 게 QUIC이에요.<br>
전송 계층의 기능을 **UDP 위의 애플리케이션 계층으로 옮긴** 거예요.

 <mark class="mint">왜 굳이 UDP 위에 만들었을까?</mark><br>
- TCP를 고치려면 운영체제 커널을 바꿔야 해요. 게다가 인터넷 중간의 방화벽이나 공유기 같은 장비들이 "TCP는 이렇게 생겨야 해"라고 가정하고 있어서, 새 기능을 넣으면 중간에서 막히기도 해요.
- 완전히 새로운 전송 프로토콜을 만들면 중간 장비들이 모르는 프로토콜이라 통과를 안 시켜 줄 수 있어요.
- UDP는 이미 어디서나 통과돼요. 그래서 UDP를 겉포장으로 쓰고, 안에서 원하는 기능을 앱 코드로 구현하면 이런 문제를 다 피할 수 있어요.
- 이렇게 하면 Chrome만 업데이트해도 새 프로토콜이 바로 퍼져요. 구글이 Chrome과 YouTube로 빠르게 배포할 수 있었던 이유예요.

Chrome으로 구글 사이트에 들어가면 실제로 QUIC으로 통신한대요!<br>
다른 기업들도 쓰기 시작하면서 **HTTP/3**라는 이름으로 표준화됐어요.<br>

- 연결을 맺을 때 reliability(신뢰성), 혼잡 제어, authentication(인증), encryption(암호화) 상태를 1 RTT에 다 맞춰요. 
  - TCP + TLS는 handshake를 두 번 순서대로 해야 해요.
- QUIC 연결 하나 위에 여러 application-level stream을 같이 올리고, congestion control은 공통으로 써요.(multiplex)
- stream끼리 HOL(head-of-line) blocking이 없어요.
  - HOL(head-of-line) blocking: 맨 앞(head)이 막히면 줄(line) 전체가 멈추는 것
  - TCP는 데이터 한 줄이라 packet 하나가 빠지면 상관없는 데이터까지 다 기다려요. QUIC은 stream마다 줄을 따로 세워서, 빠진 stream만 기다리고 나머지는 계속 가요.

> 💡 **QUIC이 항상 TCP보다 빠른 건 아니에요!**<br>
> 이름이 "quick"이라서 무조건 TCP보다 빠르다고 착각하기 쉬워요.<br>
> 그건 구글이 자기 프로토콜을 팔려고 포장한 거에 가깝고, 빠를 때도 있지만 오히려 안 좋을 때도 있대요. 이름만 보고 기대하지 말기!

---

## 요약

이번 글에서는 혼잡이 뭐고 왜 생기는지부터, TCP가 이걸 어떻게 다루고 얼마나 공평한지, 그리고 전송 계층이 어디로 가고 있는지까지 쭉 훑어봤어요.<br>
보람있죠?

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

[중요한것!]

1. TCP 혼잡 제어는 **loss 기반**이에요.
2. 속도를 바꾼다는 건 결국 **cwnd를 바꾼다**는 거예요.
3. **timeout이랑 triple duplicate ACK의 차이** (ssthresh는 둘 다 절반, cwnd만 달라요)



### 참고 자료
- Sangtae Ha, Injong Rhee, Lisong Xu, "CUBIC: A New TCP-friendly High-Speed TCP Variant," ACM SIGOPS OSR, 2008
- RFC 8312, CUBIC for Fast Long-Distance Networks
