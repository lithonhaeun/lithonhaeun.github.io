---
title : 컴퓨터 네트워크 [Internet Protocol][1편]
description: "네트워크 계층 개론부터 IPv4·IPv6 헤더, fragmentation, classful addressing과 subnetting까지 정리해요."
---

# Internet Protocol (1): 네트워크 계층 개론부터 subnetting까지

## 들어가며

지난 편까지 TCP를 쭉 공부했죠?<br>
이번에는 한 계층 내려가서 **인터넷 프로토콜**(IP)을 다뤄볼게요! 

이번 글의 흐름은 이래요.

1. **Part 1 — Network Layer Introduction:** 네트워크 계층이 하는 일, forwarding과 routing, data plane과 control plane(per-router와 SDN), 서비스 모델과 QoS, best effort가 성공한 이유
2. **Part 2 — Internet Protocol Basics:** IP가 제공하는 서비스, IPv4 헤더의 각 필드, IP의 역다중화, IPv6 헤더와 바뀐 점
3. **Part 3 — IPv4 Fragmentation:** MTU 때문에 라우터가 datagram을 쪼개는 이유, reassembly는 목적지에서만, length·MF·offset 계산
4. **Part 4 — IPv4 Options:** record route, source route, timestamp, 그리고 IPv4 옵션이 사실상 안 쓰이는 이유
5. **Part 5 — IP Addressing (1):** IPv4·IPv6 주소 표기, classful addressing과 network mask, subnetting과 subnet mask

>내용이 길어서 1편, 2편으로 나누어 진행할게욤 

그럼 시작해볼게용!

---

## Part 1. 네트워크 계층 개론 (Network Layer Introduction)

3계층 네트워크 레이어를 배운 지 좀 오래됐으니까, 개론을 다시 훑으면서 그때 가볍게 넘어갔던 부분을 조금 더 자세히 볼게요.

### 1-1. 네트워크 계층이 하는 일

![모든 호스트와 라우터에 네트워크 계층이 있다](/assets/img/major/computer-network/2026-11-24-컴퓨터-네트워크-internet-protocol/internet-protocol-1.png)

네트워크 계층은 상위 계층에 일종의 **물류 배송 서비스**를 제공해요.<br>
데이터를 보내는 sending host에서 받는 receiving host까지 데이터를 잘 전달하는 게 목표예요.<br>
- **sender:** segment를 datagram으로 encapsulation해서 link layer로 넘겨요.
- **receiver:** datagram을 풀어서(decapsulation) segment를 transport layer protocol로 전달해요.

물류 배송이니까 <mark>네트워크의 모든 노드가 네트워크 계층을 가지고 있어야 동작해요.</mark><br>
물론 브리지, 허브, 리피터처럼 2계층이나 1계층에서만 동작하는 장비도 있지만, 그런 걸 빼면 사실상 인터넷의 모든 기기에 네트워크 계층이 들어 있어요.

인터넷에 초점을 맞추니까 노드는 **호스트**와 **라우터**로 나눠서 봐요.<br>
호스트는 데이터를 만들거나 받는 컴퓨터예요.<br>
그리고 IP를 얘기할 때 진짜 중요한 건 **라우터**예요! 호스트가 보낸 데이터를 실제로 받아서 전달하는 일, 즉 forwarding을 라우터가 하거든요.

라우터는 두 관점에서 이해하면 돼요.

- 라우터에 IP datagram이 도착하면 **헤더 필드를 체크**해서 어디로 보낼지 판단해요.
- 라우터 입장에서 보면, input port에 도착한 datagram을 **output port로 옮기는** 일이에요.


>한 줄로 정리하면, **IP는 주소는 end-to-end로 유지하면서, 실제 배달은 라우터들이 hop-by-hop으로 
> 한 칸씩 넘겨주는 방식** 이에요.<br>

---

### 1-2. 두 가지 핵심 기능: forwarding과 routing

![Forwarding과 routing](/assets/img/major/computer-network/2026-11-24-컴퓨터-네트워크-internet-protocol/internet-protocol-2.png)

앞으로 네트워크 계층의 대표 기능을 말해 보라고 하면, 
**forwarding과 routing** 인데요.

- <mark class="pink"><strong>Forwarding:</strong></mark> 라우터 한 대 안에서 일어나는 일
  - 라우터의 input link로 들어온 packet을 알맞은 output link로 옮기는 거예요. 앞에서 말한 라우터의 두 번째 관점 그대로죠.
- <mark class="pink"><strong>Routing:</strong></mark> 라우터 한 대 안에서 일어나는 일
  - source에서 destination까지 packet이 갈 경로를 정하는 거예요. 이걸 위한 알고리즘이 routing algorithm이에요.

**교통 네트워크로 비유해 볼게요.**<br>
forwarding은 일종의 **교차로**예요. 교차로 신호등은 직진할지, 왼쪽으로 갈지, 오른쪽으로 갈지를 제어해서 차가 다음 길로 갈 수 있게 해 주죠.<br>
그런데 신호등이 차들이 어디서 출발해서 어디로 가는지 알고 그렇게 할까요? 아니죠! 자기 교차로 안에서만 소통이 원활하게 해 줄 뿐이에요.<br>
반면 출발지에서 목적지까지 가는 경로를 찾는 문제는 따로 있고, 이걸 routing이라고 불러요.

사람이 운전할 때는 둘을 같이 해요. 네이버 지도나 T맵으로 경로를 확인하고, 교차로에 도착하면 거기서 어디로 갈지는 스스로 처리하잖아요.

<mark class="mint">그럼 왜 굳이 둘을 나눌까요?</mark><br>
실제로 처음 네트워크를 설계한 사람들은 둘을 구분하지 않았대요. 필요성을 못 느꼈으니까 네트워크 계층이 할 일을 그냥 합쳐서 구현한 거죠.<br>
그런데 forwarding은 **지역적으로** 일어나는 일이 많아요. 그 위치에서 내부 상태나 동작을 바꾸는 데 초점이 있어요.<br>
반면 routing은 **전체 숲을 볼 수 있어야** 해요. 어디로 가는 게 좋은 길인지는 혼잡 같은 문제가 생기면 계속 바뀌니까요.<br>
그래서 둘을 나눠서 전문적으로 다루는 게 좋은 거예요.

---

### 1-3. Data plane과 control plane

![Data plane과 control plane](/assets/img/major/computer-network/2026-11-24-컴퓨터-네트워크-internet-protocol/internet-protocol-3.png)

<mark class="pink"><strong>Data plane</strong></mark>(데이터 평면)은 라우터 혼자, 지역적으로 동작하는 기능이에요(local, per-router function).<br>
도착한 packet을 처리하는 것과 관련이 많아서 데이터 평면이라고 불러요.<br>



<mark class="pink"><strong>Control plane</strong></mark>(제어 평면)은 라우터와 라우터가 서로 정보를 나누면서 동작해야 하는 부분이에요.<br>
전체 네트워크 상태를 모르면 어디가 혼잡한지, 이쪽 경로로 갈 수 있는지 알 수가 없으니까 제어를 잘할 수 없겠죠?<br>
그래서 숲을 보는 로직, 즉 **network-wide logic**을 다뤄요. source host에서 destination host까지의 end-end path를 라우터들 사이에서 어떻게 정할지 결정해요.


방금 내용이랑 이어지는데요, 네트워크 계층을 건물의 한 층처럼 3차원으로 생각하고 **data plane**과 **control plane**으로 나눠서 얘기하기도 해요.
![img.png](/assets/img/major/computer-network/2026-11-24-컴퓨터-네트워크-internet-protocol/internet-protocol-28.png)
**아래 판, data plane (초록)**
- 동그라미 세 개는 라우터예요.
- 주황 화살표는 packet이 라우터를 한 칸씩 넘어가는 경로예요. 앞에서 말한 hop-by-hop forwarding이 이거예요.
- 각 라우터는 옆 라우터와 상의하지 않고, 자기 표만 보고 혼자 빠르게 처리해요. 그래서 **local**이에요.

**위 판, control plane (보라)**
- 보라색 점끼리 이어진 선은 라우터들이 서로 정보를 주고받는 걸 나타내요. 어디가 막혔는지, 어느 링크가 끊겼는지 같은 정보예요.
- 전체를 알아야 좋은 경로를 고를 수 있어서 **network-wide**예요. 하는 일은 routing이에요.

**두 판 사이 점선 화살표**
- 위에서 계산한 결과(forwarding table)를 아래 판의 각 라우터에 내려보내는 거예요.
- 그래서 관계를 한 줄로 쓰면 "위층이 표를 만들고, 아래층은 그 표대로 보낸다"예요.

>지금 인터넷에서는 **호스트가 아니라 라우터가 경로를 정해요.** 그래서 이런 정보를 모으고 처리하는 것도 라우터예요. 앞의 운전 비유 때문에 헷갈릴 수 있어요!
{:.warn}

---

### 1-4. Control plane을 구현하는 두 가지 방법

![Per-router control plane과 SDN](/assets/img/major/computer-network/2026-11-24-컴퓨터-네트워크-internet-protocol/internet-protocol-4.png)

요즘은 두 가지 방법이 쓰여요.

#### ① Per-router control plane (traditional routing algorithms)
routing algorithm을 각 라우터에 구현해서, 라우터마다 따로 경로를 판단하는 방식이에요.<br>
알고리즘 수업에서 배운 Dijkstra나 Bellman-Ford 같은 알고리즘을 **여러 라우터가 나눠서 돌릴 수 있는 형태로** 바꿔서 실제 라우터에 적용한 것들이 쓰여요.<br>

그림을 보면 각 라우터의 머리 부분(프로세싱하는 부분)에 routing algorithm이 따로따로 설치되어 있어요.<br>
알고리즘을 돌리려면 입력이 있어야 하니까, 다른 라우터와 **일정 주기로 소통**해서 지금 네트워크 상황을 모아요.<br>
입력이 모이고 Dijkstra 같은 알고리즘을 돌리면, 도착한 packet의 목적지에 따라 1번, 2번, 3번 중 어느 포트로 내보낼지 계산할 수 있어요.

그 계산 결과를 정리해 둔 게 테이블이에요.<br>
첫 번째 열에는 목적지 주소 값이, 두 번째 열에는 output port가 정리되어 있어요. (그림은 4비트로 단순화했고, 실제로는 주소 하나하나가 아니라 주소 범위 단위로 적어요.)<br>
이 라우터 안에서 input에서 output으로 전달하는 기능이니까 forwarding이라는 이름을 붙여서 <mark class="pink"><strong>local forwarding table</strong></mark>이라고 불러요.

테이블이 만들어지면 라우터는 그걸 보고 **엄청 빠르게** packet을 분류해서 출력 포트로 내보내요.<br>
<mark class="mint">빠르다는 걸 강조하는 이유는, packet이 올 때마다 routing algorithm을 돌릴 수는 없기 때문이에요.</mark> 시간이 어마어마하게 걸리거든요.<br>
그리고 라우터들은 예를 들어 1분에 한 번씩 정보를 주고받아 업데이트하니까, 특별한 일이 없으면 그 1분 동안은 테이블을 바꿀 필요가 없어요.<br>
그래서 실제 forwarding은 **테이블 기반**으로 일어나요.

#### ② Software-Defined Networking (SDN)
이름 그대로 네트워크를 연결하는 방법을 **소프트웨어로 정의**한다는 뜻이에요.<br>
위의 알고리즘은 한번 라우터에 설치되면 바꾸기 힘든데, SDN은 소프트웨어로 정의하니까 쉽게 바꿀 수 있다는 게 장점이에요.

SDN은 보통 라우터와 따로 **원격 서버**(remote controller)를 운영해요.<br>
근데 서버를 하나만 두면 안 좋아요. 그 서버가 죽으면 전체 네트워크의 경로를 판단하는 두뇌가 죽는 거니까 큰일이죠.<br>

컨트롤러들은 각 라우터에서 네트워크 상황을 모아요. 라우터는 적어도 자기 주변 상황은 알고 있을 테니까요.<br>
정보를 받은 컨트롤러는 라우터마다 어떤 packet이 오면 어디로 forwarding할지 테이블을 계산해서 **라우터에 내려보내 설치**해요(remote controller computes, installs forwarding tables in routers).<br>
그러면 라우터는 똑같이 destination address를 보고 output port를 정해요. (그림의 CA는 각 라우터에 있는 control agent예요.)

#### ③ 두 방식 비교

| | Per-router (traditional) | SDN |
| --- | --- | --- |
| 계산 위치 | 각 라우터가 따로 | 원격 컨트롤러가 한 곳에서 |
| 장점 | 잘 만든 분산 알고리즘이 설치되면 일부 라우터가 고장 나도 자동 복구 | 전체 그림을 정확히 계산해 라우터를 원하는 대로 동작시킴, 교체 쉬움, 다양한 필드 활용 |
| 단점 | 멀리 있는 라우터와 정보 공유가 어렵고, 전달 시간 때문에 정보 불일치가 생김, 소수의 전문가만 설정·변경 가능 | 컨트롤러가 고장 나면 전체가 고장 날 수 있음 |

per-router 방식에서 이웃 라우터끼리는 정보 교환이 빨라서 괜찮을 수 있어요.<br>
그런데 몇 홉 떨어진 라우터와 데이터를 나누는 방법을 설계하는 것도 쉽지 않고, 정보가 전달되는 시간까지 생각하면 정보가 서로 안 맞아서 이상한 결과가 나오는 상황까지 다 처리해야 해요.<br>
앞에서 Dijkstra를 그대로 안 쓰고 분산 알고리즘으로 바꾼다고 한 이유가 이거예요.<br>
각 라우터가 따로 계산해서 처음엔 결과가 안 맞더라도 결국 어떤 값으로 **수렴**한다는 걸 분산 알고리즘에서 배우는데, 이걸 고려 안 하면 구현 자체가 힘들어요.

SDN 장점이 하나 더 있어요!<br>
destination address 하나로만 판단하는 건 사실 아주 적은 정보만 쓰는 거예요.<br>
SDN은 소프트웨어로 정의되니까 **포트 번호나 Ethernet MAC address 같은 다른 필드**까지 써서 forwarding하는 방식도 만들 수 있어요. 그래서 더 다양한 상황을 실현하는 데 더 유연하다고 주장하기도 해요.


#### ④ SDN은 어디서 먹혔을까요?

traditional 방식은 80, 90년대 인터넷이 커지면서 이미 모든 기기에 설치됐어요.<br>
네트워크는 고장 나면 난리가 나니까, 운영하는 사람들은 엄청난 돈벌이가 되는 게 아니면 바꿀 생각이 전혀 없어요.<br>
SDN은 2000년대 초반에 처음 제안됐는데, 유연한 건 좋지만 일반 통신사 입장에서는 굳이 들여올 이유가 별로 없었던 거죠.

반면 **클라우드 컴퓨팅**이 SDN이랑 거의 비슷한 시기에 등장했어요<br>
클라우드는 컴퓨팅 자원을 유연하게 제공하는 건데, 컴퓨팅 자원만 유연하고 네트워크 자원이 안 유연하면 자원을 나눠 주기가 힘들어요. 데이터를 전달해야 하니까요.<br>
그래서 SDN이 클라우드와 맞물려 같이 발전했어요.

특히 **데이터 센터**를 지으면서 새 네트워크 장비를 설치할 때는 옛날 방식보다 SDN으로 하자는 흐름이 생겼어요.<br>

>SDN이 실제로 쓰인 사례는 있지만(특히 데이터 센터), 전 세계 네트워크가 다 바뀌려면 아직 시간이 더 걸려요.
{:.note}

---

### 1-5. 네트워크 서비스 모델

앞에서 네트워크 계층을 물류 배송 서비스라고 했죠. 거기서 "그럼 그 택배 회사가 고객에게 무엇을 약속해 줄 수 있나?"를 묻는 거예요. 그 약속의 목록이 서비스 모델이에요.<br>
인터넷의 서비스 모델이 best effort라는 건 이미 배웠어요. 여기서는 한 걸음 더 들어가서, 인터넷이 실제로 제공하진 않지만 어떤 종류의 서비스가 있을 수 있는지 보는 거예요.
#### ① 개별 datagram 서비스와 flow 서비스

![개별 datagram 서비스와 flow 서비스](/assets/img/major/computer-network/2026-11-24-컴퓨터-네트워크-internet-protocol/internet-protocol-5.png)

서비스는 individual datagram 단위로도, flow 단위로도 줄 수 있어요.

**개별 datagram에 대한 서비스 :** packet 하나하나를 상품으로 보고 서비스를 주는 거예요. 우편물 보낼 때 보통 이렇게 서비스를 받죠.

- guaranteed delivery: 이 소포가 꼭 도착하는지
- guaranteed delivery with less than 40 msec delay: 40 ms 안에 도착하는 걸 보장. 하루 배송 같은 느낌이에요.

**Flow에 대한 서비스 :** 우리가 네트워크를 쓸 때 packet 한두 개만 주고받진 않잖아요. 수백, 수천, 수만 개를 주고받으니까 하나로 묶어서 서비스를 주는 게 나을 때가 많아요.<br>
비디오를 보는데 packet마다 서비스를 다르게 설정하면 좀 이상하겠죠? 비디오를 보는 한 세션 동안의 서비스를 보장받고 싶을 거예요.<br>
이렇게 묶인 datagram을 <mark class="pink"><strong>flow</strong></mark>라고 해요.

보통 네트워크 flow는 <mark class="mint">source와 destination이 정해진 packet들의 묶음</mark>이에요. TCP라면 포트 번호로 정해진 데이터가 오가는 걸 하나의 bidirectional flow로 볼 수 있어요.<br>
flow에 대한 서비스로는 이런 게 있어요.

flow 단위로 약속할 수 있는 것들은 이래요.
-  <mark class="pink">in-order datagram delivery</mark> (순서 보장): 비디오는 데이터가 순서대로 와야 끊김 없이 볼 수 있어요. 그래서 이걸 계약 조건에 넣는 거예요. 개별 datagram 하나에는 "순서"라는 개념이 없어서 flow 쪽에만 있어요.
-  <mark class="pink">guaranteed minimum bandwidth </mark>(최소 대역폭 보장): "이 flow엔 최소 몇 Mbps는 보장해 줄게"예요. 예를 들어 480p가 끊기지 않을 정도의 대역폭은 깔아 줘야 화질이 보장돼요.
-  <mark class="pink">restrictions on changes in inter-packet spacing</mark> (packet 간격 변화 제한): packet 사이의 도착 간격이 들쭉날쭉하지 않고 일정하게 유지되도록 제한하는 거예요. 이 들쭉날쭉함을 jitter라고 불러요. 영상이나 음성 통화는 간격이 일정해야 자연스럽게 재생돼요. 보내는 간격이아니라 도착하는 간격입다!

#### ② Quality of Service (QoS)

인터넷은 방금 말한 것들을 **하나도 보장하지 않았어요.** 처음에는 군용으로 만들어졌고, 그다음엔 학술용으로 컸기 때문에 팔 생각으로 만든 게 아니었거든요.

방금 말한 것을 best effort라고하는데요. 목적지 도착, 타이밍과 순서, 대역폭 보장을 다 안하는 겁니다.

그런데 이런 기술이 돈이 된다는 걸 알면 경영·경제 쪽 사람들이 달려들어서 상품으로 만들려고 하겠죠?<br>
그때 이쪽 동네로 들어온 말이 <mark class="pink"><strong>Quality of Service</strong></mark>(QoS)예요.<br>
네트워크가 주는 재화가 서비스가 되는 거고, 이 서비스를 어느 수준까지 해서 팔지 계약서에 쓰려고 만든 단어예요.

>QoS는 보통 **o를 소문자로** 써요. QOS라고 다 대문자로 쓰는 사람도 있지만 가급적 Q, o, S로 써 주세요!
{:.tip}

#### ③ 서비스 모델 비교

| Network Architecture | Service Model | Bandwidth | Loss | Order | Timing |
| --- | --- | --- | --- | --- | --- |
| Internet | best effort | none | no | no | no |
| ATM | Constant Bit Rate (CBR) | constant rate | yes | yes | yes |
| ATM | Available Bit Rate (ABR) | guaranteed min | no | yes | no |
| Internet | IntServ Guaranteed (RFC 1633) | yes | yes | yes | yes |
| Internet | DiffServ (RFC 2475) | possible | possibly | possibly | no |

앞의 개념들을 Bandwidth, Loss, Order, Timing(packet 간격) 네 가지로 정리한 표예요.<br>
다시 한번! <mark>인터넷의 best effort 모델은 이 중 아무것도 보장하지 않아요.</mark><br>
강의자료 표현으로는 목적지 도착, 전달 타이밍이나 순서, end-end flow가 쓸 수 있는 대역폭 중 어느 것도 보장하지 않아요.

**ATM: CBR과 ABR.** 인터넷이 뜨던 시기에 통신사들이 차세대 인터넷 기술이라고 만든 게 **Asynchronous Transfer Mode**(ATM)예요.<br>
매일 쓰는 현금인출기(automated teller machine) 아니에요ㅎㅎ 지금은 인터넷과의 경쟁에서 져서 사라졌어요.<br>
그래도 통신사들이 이걸 만들면서 네트워크 계층 서비스 모델을 몇 가지 정의했어요.

- <mark class="pink"><strong>Constant Bit Rate (CBR):</strong></mark> bandwidth를 일정 값으로 고정해서 보내게 해 줘요. circuit switching 같은 안정적인 품질이에요. 통신사는 예전에 circuit switching 기반 전화로 돈을 벌었는데, 인터넷은 그런 품질 보장이 안 되니까 "이거 돈 되겠다!" 싶었던 거죠. 그래서 loss도 없고, 순서도 안 바뀌고, 간격도 유지되는 아주 고품질 서비스로 설계했어요.
- <mark class="pink"><strong>Available Bit Rate (ABR):</strong></mark> 싸게 쓰려는 사람들을 위한 서비스예요. CBR로 회선을 주고 남은 대역폭을 쓰게 해 주는데, 아무 제약 없이 쓰게 하면 통화도 안 될 품질이 될 테니 최솟값은 보장해 줘요(guaranteed min). loss와 timing은 보장 안 하지만, 인터넷보다는 좋아야 하니까 order는 보장해요.

ATM이 이기진 못했지만, 이런 서비스 모델로 돈을 벌 기회를 만들 수 있고 이런 기술이 필요하다는 느낌은 오실 거예요. 다만 사람들이 거기에 비싼 돈을 내기 싫었을 뿐이죠.


>결국 인터넷은 할 수 있는 만큼 노력하는 정도고, **대부분 best effort 서비스 모델**이에요.
{:.note}

---

### 1-6. Best effort는 왜 이렇게까지 성공했을까

![대역폭 공급과 CDN 복제](/assets/img/major/computer-network/2026-11-24-컴퓨터-네트워크-internet-protocol/internet-protocol-6.png)

QoS를 보장하던 ATM, IntServ는 사라지고 아무것도 보장 안 하는 best effort가 이겼어요.<br>
네트워크 연구자 입장에서는 ATM 같은 기술이 성공했으면 석박사들을 회사에 더 많이 보내서 돈을 벌 수 있었을 텐데, 그러지 못했죠ㅎㅎ 그래서 "인터넷은 대체 왜 이렇게 성공해 버렸을까?"를 돌아봅시당

#### ① 메커니즘이 단순해요

- 복잡해 보일 수 있지만 ATM 같은 걸 만드는 것보다 훨씬 간단했어요.<br>
- 그래서 전 세계에 설치할 때 트러블이 덜했어요. 잘 돌아가면 사람들은 굳이 바꿀 필요를 못 느끼고요.

#### ② 대역폭을 충분히 공급했어요 (sufficient provisioning)
- 기술, 특히 하드웨어 발전이 엄청 빨랐어요.<br>
- 케이블을 더 깔고 더 비싼 하드웨어로 bandwidth를 무진장 공급하면 voice나 video도 best effort로 충분히 품질 좋게 할 수 있었던 거예요. 실제로 그렇게 됐고요.<br>
- 그러니 유튜브를 틀어도 best effort로 전혀 안 끊기고, 앞의 기술을 굳이 고도화할 필요를 못 느끼는 거예요.<br>

#### ③ 애플리케이션 계층에서 서비스를 복제했어요 (CDN)

유튜브를 한국에서 보면 분명 한계가 있어요. 해저 케이블로 태평양을 건너야 하는데, 이건 아주 귀하고 비싼 자원이거든요.<br>
이걸 푸는 방법이 **서버 replication**이에요.<br>
<mark class="mint">미국에 있는 동영상을 한국 통신사 서버를 빌려서 복사해 두고, 한국 사용자는 한국 서버에서만 받아 가게 하는 거예요.</mark> 그러면 해저 케이블을 쓰는 횟수가 확 줄어요.<br>
이런 <mark class="pink"><strong>content distribution network</strong></mark>(CDN)가 아주 성공적으로 들어오면서 사용자들을 꽤 감당할 수 있게 됐어요.


결국 이런 얘기예요. "네트워크에 돈 쓰지 말고 **개발자를 괴롭히자**." ㅎㅎ<br>
개발자가 소프트웨어를 잘 만들고 하드웨어를 잘 깔아서 scalable한 시스템을 만들면, 앞의 QoS 기술을 안 써도 됐던 거죠.

#### ④ 혼잡 제어가 잘 동작했어요

"elastic" 서비스의 congestion control도 이런 결과를 만든 이유로 꼽혀요.

>이 중에 뭐가 제일 큰 이유였는지 밝히기는 쉽지 않아요. 처음 네트워크를 연구한 사람들은 best effort에서 더 고도화하는 걸 노렸지만, best effort가 왜 이렇게까지 성공했는지는 아직도 논란이 있대요. 강의자료 결론처럼, best effort 모델의 성공에 반박하기는 어렵다는 거죠.
{:.note}

---

## Part 2. 인터넷 프로토콜 기초 (Internet Protocol Basics)

이제 인터넷 프로토콜의 기초를 볼게요. 앞으로 인터넷 프로토콜은 줄여서 **IP**라고 부를게요.

IP는 **버전 4와 버전 6** 두 가지가 있어요. 다른 버전도 있었지만 내부 개발용이라 실제로 deploy된 적은 없대요. 그래서 보통 IP라고 하면 버전 4를 말해요.<br>
중국처럼 인터넷에 늦게 들어왔고 사용자가 많은 경우를 빼면, 아직 버전 6을 메인으로 쓰는 곳은 많지 않아요. 조금씩 바뀌고는 있어요.

### 2-1. IP가 제공하는 서비스

![IP와 TCP의 서비스 비교](/assets/img/major/computer-network/2026-11-24-컴퓨터-네트워크-internet-protocol/internet-protocol-7.png)

IP가 제공하는 서비스가 뭐냐고 물으면 세 단어로 답하면 돼요.

> Internet Protocol (IP) Version 4 [RFC 791] provides an unreliable, connectionless, and datagram delivery service

<mark>IP는 unreliable, connectionless, datagram delivery 서비스예요.</mark><br>
TCP가 **reliable, connection-oriented, byte stream delivery** 서비스였던 거랑 완전 반대죠!

- <mark class="pink"><strong>Unreliable.</strong></mark> = best effort
  - 각 datagram이 목적지에 도착한다는 **어떤 보장도 하지 않아요.** 그래서 best effort 서비스라고 불러요.<br>
  괜히 트래픽을 막 버리진 않지만, packet의 운명은 책임지지 않는 거예요. 필요한 신뢰성은 **상위 계층**이 챙겨야 해요.

- <mark class="pink"><strong>Connectionless.</strong></mark> = 라우터가 기억하지 않아요
  - circuit switching에서는 통신하려면 중간 장치들이 connection setup으로 상태를 유지해서 그쪽으로 갈 수 있게 세팅해야 했어요.<br>
  store-and-forward를 쓰는 IP는 그런 connection 개념 없이 네트워크 계층을 만들었기 때문에 connectionless라고 해요.
- <mark class="pink">datagram = 각자 독립 처리</mark>
  - 소포를 처리할 때 "아까 누가 이런 소포 보냈었지?"를 활용하지 않는다는 뜻이에요. 
  - 같은 출발지에서 같은 목적지로 가는 datagram이라도 하나하나 따로 표를 보고 처리해요. 그래서 중간에 표가 바뀌면 서로 다른 경로로 갈 수 있고, 결과적으로 순서가 뒤바뀌어 도착할 수도 있어요.
 
즉 **라우터들은 통신에 대한 state information을 따로 갖고 있지 않아요.** 그래서 원칙적으로 <mark class="mint">각 datagram은 독립적으로 처리돼요.</mark><br>
  소포를 다룰 때 "아까 누가 이런 소포를 보냈었지?" 같은 걸 활용하지 않는다는 거예요.

---

### 2-2. IPv4 헤더

IP가 주고받는 PDU인 datagram은 헤더와 payload로 이루어져 있어요.

- **헤더:** 최소 20바이트, 최대 60바이트
- **datagram 전체:** 최대 65,535바이트 (2^16 − 1)

![IPv4 헤더](/assets/img/major/computer-network/2026-11-24-컴퓨터-네트워크-internet-protocol/internet-protocol-8.png)

그림은 32비트(4바이트) 기준으로 잘라서 2차원으로 그린 거예요.

#### ① 첫 번째 줄: Version, IHL, ToS, Total Length

**Version (4 bits).** IP의 버전이 적혀 있어요. IPv4면 0100, 즉 4예요. IPv4와 IPv6는 서로 호환되지 않아요(not interoperable).

**Internet Header Length, IHL (4 bits).** TCP에서도 비슷한 걸 봤었죠?<br>
헤더 길이를 4비트로 나타내는데, 이 값을 **4배**로 뻥튀기해서 계산하니까 최대 15 × 4 = 60바이트까지 표현돼요.<br>
그럼 IHL의 최솟값은? 헤더가 최소 20바이트니까 **5**예요.

**Type of Service, ToS (8 bits).** 원래는 IP가 나르는 배송물이 뭔지, 그래서 네트워크에서 어떤 처리를 받아야 하는지 적으려고 만든 필드예요.<br>
그런데 이 개념은 **폐기돼서 지금은 안 쓰여요.**

**Total Length (16 bits).** 지금 IP datagram의 전체 길이예요. **헤더까지 포함**이에요!<br>
16비트니까 2^16 − 1 = 65,535가 앞에서 말한 최대 크기가 돼요.<br>
IPv4에는 payload length 필드가 따로 없어서, payload 길이는  <mark class="pink">Total Length − Header Length로 구해요. </mark>

#### ② 두 번째 줄: Identification, Flags, Fragment Offset

![fragmentation용 세 필드](/assets/img/major/computer-network/2026-11-24-컴퓨터-네트워크-internet-protocol/internet-protocol-9.png)

이 줄이 **진짜 중요해요.** IP fragmentation 관련 필드가 여기 다 모여 있어요.<br>
자세한 계산은 뒤의 Part 3에서 볼 건데, 간단히 말하면 datagram이 라우터를 거쳐 가다가 **잘리는(fragment) 경우**가 있고, 그걸 처리하기 위한 필드들이에요.

<mark class="pink"><strong>Identification (16 bits).</strong></mark> fragmentation 말고도 따로 언급되는 필드라 이름을 꼭 기억해 두세요.<br>
**송장 번호, 조회 번호**라고 생각하면 돼요. 택배 받을 때 택배 번호로 배송 조회하잖아요? 원래 그런 목적으로 붙은 번호예요.<br>
원래는 호스트가 datagram을 보낼 때마다 1씩 늘려서 붙였어요.

**Flags (3 bits).** 첫 번째는 reserved, 예약만 해 두고 안 써요. 나머지 두 개만 써요.

- <mark class="pink"><strong>Don't Fragment (DF):</strong></mark> "쪼개지 마!"라는 표시예요. 배송 중에 쪼개야 하는 상황이 와도 쪼개서 보내지 말고 **차라리 버리라**는 뜻이에요. 실제로 1로 표시하면, 쪼개야 하는 상황에서 버려져요.
- <mark class="pink"><strong>More Fragments (MF):</strong></mark> 이 fragment 말고도 **뒤에 fragment가 더 있으니** 잘 처리해 달라고 알려 주는 flag예요.
  - 1이면 뒤에 조각이 더 있다, 0이면 마지막 조각(또는 안 쪼개진 것)이에요.

**Fragment Offset (13 bits).** 쪼개진 조각이 원래 데이터의 어디에 해당하는지 나타내요. 실제 값은 8로 나눠서 적는데, 자세한 건 Part 3 예시에서 볼게요.


#### ③ 세 번째 줄: TTL, Protocol, Header Checksum

![TTL은 홉마다 1씩 줄고 0이 되면 버려진다](/assets/img/major/computer-network/2026-11-24-컴퓨터-네트워크-internet-protocol/internet-protocol-10.png)

<mark class="pink"><strong>Time-to-Live, TTL (8 bits).</strong></mark> IP datagram이 **몇 홉까지 살아남을 수 있는지** 적는 필드예요. 라우터를 거쳐서 다른 네트워크로 한 번 넘어가는 걸 홉이라고 했죠?

예를 들어 TTL을 16으로 세팅해서 보냈다고 해 볼게요.<br>
첫 번째 라우터가 이 값을 1 줄이고 다음 네트워크로 보내요. 다음 라우터도 1 줄이고 보내요.<br>
16, 15, 14... 이렇게 줄어들다가 <mark>0이 되는 순간, 그걸 처리하는 라우터가 datagram을 버려요.</mark><br>
이때 source는 ICMP 메시지로 이 사실을 알게 돼요.

<mark class="mint">TTL 필드를 만든 이유는 loof  때문이에요.</mark><br>
경로 설정이 잘못돼서 네트워크에 뺑뺑이 도는 사이클이 생겼는데, packet이 없어지지 않고 forward, forward, forward... 되면 네트워크에 packet이 계속 쌓이겠죠?<br>
이걸 막으려고 datagram이 살아남을 수 있는 최대 홉 수를 TTL로 제한하는 거예요.

>예시로 16을 들었지만, 요즘 네트워크에서는 **64 정도**를 추천해요(RFC 1122). 128이나 255처럼 더 큰 값을 쓰기도 해요.
{:.tip}

**Protocol (8 bits).** 네트워크 계층에서 **demultiplexing**을 하기 위한 필드예요.<br>
- demultiplexing = 헤더에 적힌 식별자(Protocol 번호, 포트 번호)를 보고 받은 데이터를 알맞은 상위 주인에게 넘겨주는 것

IP 위에는 TCP도, UDP도, 다른 프로토콜도 있을 수 있어요. 도착한 datagram을 TCP에 넘겨야 하면 protocol 필드 값이 TCP를 가리키게 세팅돼 있어야 해요.<br>
이 값을 보고 TCP 프로그램에 보낼지, UDP 프로그램에 보낼지 정하는 거예요.<br>
번호는 TCP가 6, UDP가 17이랍니당

**Header Checksum (16 bits).** checksum으로 오류가 있는지 확인하는데, 이름이 **header** checksum이라는 데 주목해 주세요!<br>
IP는 자기가 나르는 데이터의 신뢰성을 보장하지 않는다고 했죠(unreliable). 예를 들어 라우터가 input에서 output 포트로 옮기다가 복사를 잘못했을 수도 있지만, 그런 건 전혀 확인 안 해요.<br>
<mark class="mint">다만 송장이 틀리면 문제가 되니까, 송장에 해당하는 헤더 부분만 checksum을 계산해요.</mark> 
#### ④ 나머지: 주소와 옵션

마지막 두 줄은 **Source IP Address**, 그다음 **Destination IP Address**예요. source 다음에 destination이 온다는 건 여러 번 강조하셨으니 꼭 기억해요.<br>
IPv4 주소는 32비트라서 한 줄씩 차지해요.

이렇게 5줄, **20바이트가 기본 IP 헤더**예요. 여기에 최대 **40바이트**의 옵션이 붙을 수 있어요.<br>
그 뒤에 데이터가 들어가는데, 보통 **payload**라고 불러요.

---

### 2-3. IPv4 헤더 필드 자세히 보기

#### ① Identification : 16비트 필드

아까 송장 번호라고 했던 그 필드예요. 원래는 호스트가 보내는 datagram 하나하나를 구분하려고, **보낼 때마다 1씩 늘려서** 붙였어요.

<mark class="mint">그럼 송장 번호니까 IP에서 엄청 중요하지 않을까요?</mark><br>
송장 번호는 유일하기도 하고, 1씩 늘어나니까 몇 번째로 보낸 건지 **순서**를 알려 주는 것처럼 보여요.<br>
그런데 IP는 **순서를 보장하지 않는다**고 했잖아요(2-1). 그래서 번호를 붙여도 라우터들은 전혀 관심이 없고 동작에 관여하지 않아요.<br>
순서를 맞추는 건 TCP의 **sequence number**가 하는 일이에요. Identification이 아니에요!

이 필드가 진짜 쓰이는 순간은 **fragmentation**이에요.<br>
datagram 하나가 여러 조각으로 쪼개지면, 목적지에서 "이 조각들이 원래 같은 datagram이었다"는 걸 알아야 다시 붙일 수 있잖아요.<br>
그래서 같은 datagram에서 나온 조각들은 <mark class="pink"><strong>모두 같은 Identification 값</strong></mark>을 가져요. Flags(MF)와 Fragment Offset이랑 한 세트로 쓰여요.

>Identification은 **fragmentation과 reassembly 말고 다른 목적으로 쓰면 안 돼요**(RFC 6864, MUST NOT). 송장 번호라고 해서 순서 정렬용으로 쓰는 게 아니에요!
{:.warn}
 
- 16비트라서 값이 65,536개뿐이에요. 요즘처럼 빠른 링크에서는 금방 한 바퀴 돌아서, 모든 datagram에 유일한 번호를 붙이는 게 사실상 불가능해졌어요.
- 1씩 늘어나는 성질을 이용해서 남의 서버가 packet을 얼마나 보내는지 몰래 추측하는 식으로, 원래 목적과 다르게 쓰이는 일도 있었어요.

그래서 "이 필드는 쪼개진 조각을 다시 붙일 때만 의미가 있다"고 정리한 거예요.

참고: IPv6에는 (기본 헤더에서의) fragmentation이 없다. 그래서 Identification, Flags, Fragment Offset이 아예 없다. 중간 라우터는 쪼개지 않고, 꼭 필요하면 출발지 호스트만 확장 헤더로 쪼개요(2-5 ③).

#### ④ Time-to-Live(TTL): 8비트 필드

TTL이 홉마다 1씩 줄고 0이 되면 버려진다는 건 2-2에서 봤죠? 슬라이드에는 그 뒷이야기가 더 있어요.

- **거칠 수 있는 라우터 수의 상한**이에요. 
  - 권장값은 RFC 1122 기준 **64**이고, 운영체제에 따라 128이나 255를 쓰기도 해요.
- datagram을 forwarding하는 **모든 라우터가** 1씩 줄여요. 
0이 되면 그 라우터가 datagram을 버리고, source에게 <mark class="pink">
<strong>ICMP</strong></mark> 메시지(Time Exceeded)를 보내서 "네 packet 수명 
다 돼서 버렸어"라고 알려 줘요. ICMP는 다다음편에 다룰게요 ㅜㅜ
- **왜?** 인터넷에서 packet이 **루프를 도는 걸 막기 위해서**예요. 라우팅 설정이 잘못돼서 A → B → C → A로 도는 사이클이 생겨도, TTL만큼만 돌다가 자동으로 사라져요. 일종의 안전장치예요.

<mark class="mint">그런데 홉 수를 세는 필드인데 이름은 왜 "Time"-to-Live일까요?</mark><br>
원래 설계(RFC 791)에서는 **초 단위의 최대 수명**이었어요. "이 datagram은 최대 64초까지 산다"는 식으로요.<br>
라우터는 처리하는 데 걸린 시간만큼 빼되, 1초도 안 걸렸어도 **최소 1은 빼야** 했어요.<br>
그런데 실제 라우터는 처리에 1초도 안 걸리니까, 결국 다들 그냥 1씩 빼는 걸로 굳었어요. 그래서 사실상 **시간이 아니라 홉 수**가 됐어요.<br>

IPv6에서는 이름을 아예 Hop Limit로 바뀝니다!

>TTL을 거꾸로 이용한 게 **traceroute**(윈도우는 `tracert`)예요. TTL을 1, 2, 3...으로 늘려 가며 보내면, 경로상의 라우터들이 차례로 ICMP를 돌려보내요. 그걸 모으면 내 packet이 거쳐 가는 라우터 목록이 나와요. 루프 방지용 필드가 경로 추적 도구가 된 거죠!
{:.tip}

#### ⑤ Protocol과 Header Checksum 

 <mark class="pink"><strong>Protocol (8 bits).</strong></mark> payload에 어떤 종류의 데이터가 들어 있는지 번호로 적어요(UDP는 17, TCP는 6 등).<br>
이 필드 덕분에 IP는 **여러 종류의 프로토콜 데이터를 실어 나를 수 있어요.** 받은 쪽은 이 번호를 보고 위층의 누구에게 넘길지 정하는데, 이게 **demultiplexing**이에요.<br>
- 6이면 TCP 모듈로
- 17이면 UDP 모듈로

번호는 외울 필요 없어요. 여기에 TCP, UDP만 오는 게 아니라는 함정은 바로 다음 2-4에서 볼게요.

 <mark class="pink"><strong>Header Checksum (16 bits).</strong></mark> 2-2에서 본 것처럼 **IPv4 헤더에 대해서만** 계산해요. 데이터 부분이 맞는지는 IP가 확인하지 않아요.<br>
하나 더 알아 두면 좋은 게 있어요. TTL이 홉마다 바뀌죠? 헤더 값이 바뀌면 checksum도 달라지니까, <mark class="mint">라우터는 홉마다 TTL을 줄이고 checksum을 다시 계산해서</mark> 내보내요. 받았을 때 checksum이 안 맞으면 그 datagram은 버려요.<br>

#### ⑥ Options 길이는 가변이지만, <span style="color:red">32비트 경계에서 끝나야 한다</span>

- 길이가 바뀌지만 **32비트 경계에서 끝나야** 해요. 그래서 1바이트짜리 **NOP**(No operation), **EOP**(End of option) 옵션으로 빈자리를 채워요(padding). 32비트 단위로 맞춰야 처리하기 편하니까요.
  - 가변 길이지만 32비트(4바이트) 경계에서 끝나야 해요(IHL이 4바이트 단위라서).
- 옵션은 datagram마다 골라서 붙일 수 있어요. 전체 목록은 IANA 사이트에 정리돼 있어요.
  - https://www.iana.org/assignments/ip-parameters/ip-parameters.xhtml
- 그런데 <mark>표준 옵션 대부분은 지금 거의, 혹은 전혀 안 쓰여요.</mark> 기업 네트워크 경계의 방화벽이 IPv4 옵션이 붙은 datagram을 막거나 옵션을 떼어 버리기 때문이에요.

![img_1.png](/assets/img/major/computer-network/2026-11-24-컴퓨터-네트워크-internet-protocol/internet-protocol-29.png)

- 여러 바이트짜리 옵션은 Type(8) · Length(8) · Value(가변), 즉 TLV 형식이에요. 옵션 여러 개를 연달아 넣을 수 있어요.
- Type = Copy(1) · Class(2) · Number(5)
  - Copy: 0이면 첫 fragment에만, 1이면 모든 fragment에 복사해요. source route는 1, record route와 timestamp는 0이에요.
- 표준 옵션 대부분은 지금 거의 안 쓰여요. 기업망 경계 방화벽이 막거나 떼어 내서예요.
---

### 2-4. IP의 역다중화

![protocol 필드로 다음 주인을 정한다](/assets/img/major/computer-network/2026-11-24-컴퓨터-네트워크-internet-protocol/internet-protocol-11.png)


앞의 설명만 들으면 protocol 필드에는 TCP, UDP 같은 **전송 계층** 프로토콜 값만 적힌다고 착각할 수 있어요.<br>
그런데 여기 올 수 있는 것 중에는 **네트워크 계층**으로 분류되는 것도 있어요. <mark class="mint">뒤에서 배울</mark> <mark class="pink"><strong>ICMP</strong></mark><mark class="mint">도 IP의 protocol 필드에 올 수 있어요.</mark> 그림처럼 IGMP, OSPF도 마찬가지예요.

>Protocol 필드에는 ICMP 같은 3계층 프로토콜도 온다
>{:.tip}

---

### 2-5. IPv6 헤더

#### ① 단순함을 위해 다시 만든 헤더

![IPv4 헤더와 IPv6 헤더 비교](/assets/img/major/computer-network/2026-11-24-컴퓨터-네트워크-internet-protocol/internet-protocol-12.png)

**IPv6**는 차세대 인터넷 프로토콜(IPng)이라는 이름으로 처음 개발됐다가 버전 6으로 최종 결정됐어요.<br>
IPv4가 실제로 전 세계에 deploy된 다음에 만든 기술이라, 앞에서 만든 것 중 필요 없던 걸 빼고 **단순하게** 만드는 데 초점이 맞춰져 있어요.

앞에서 인터넷 속도가 엄청 빨라졌다고 했죠? 그 말은 라우터가 처리해야 할 packet 양도 확 늘었다는 뜻이에요.<br>
그런데 IP에 필드가 많으면 필요에 따라 그걸 일일이 확인해야 하니까 라우터의 계산 비용이 올라가요.<br>
그래서 IPv6를 만든 사람들은 <mark>필드 수를 엄청 줄였어요.</mark>

 <mark class="mint"><strong>Version:</strong></mark> 첫 4비트는 바꾸면 안 돼요. IPv4와 IPv6가 같은 네트워크에 흐르니까, 이 값이 6인지 보고 IPv6인지 확인해요.

**Header Length 제거 → 40바이트 고정.** 원래 Version 뒤에는 IHL이 있었는데, IPv6에는 없어요!<br>
헤더 길이가 바뀌는 걸 확인해서 메모리 공간을 세팅하는 것 자체가 엄청난 오버헤드라고 봤고, **헤더를 고정값으로** 만들어야 빠르게 처리할 수 있다고 판단해서 없앴대요.

 <mark class="mint"><strong>Traffic Class:</strong></mark> DiffServ와 
 ECN이 IPv6와 비슷한 시기에 만들어져서 이 자리를 추가해 뒀어요. 


<mark class="pink"><strong>Flow Label (20 bits).</strong></mark> identification이랑 비슷한데 다른 개념이에요.<br>
개별 datagram에 송장 번호를 붙이는 건 실제 택배나 우편에서는 중요하지만, IPv4에서는 fragmentation 말고는 전혀 활용 안 했잖아요.<br>
서비스를 고도화한다고 생각해 보면, 누군가 비디오를 보고 있으면 그 flow를 구분해서 특별 대우를 해 주고 돈을 벌고 싶을 수 있어요.<br>
개별 송장 번호는 필요 없고, <mark class="mint">"유튜브는 몇 번 flow다"를 구분하는 식별자</mark>를 붙이겠다는 게 flow label이에요.

>flow label은 사용법이 표준화가 잘 안 돼 있어서, 일반 인터넷보다는 데이터 센터나 기업 네트워크처럼 서비스를 고도화하고 싶은 회사들이 각자 방법으로 번호를 붙여요. 수업에서는 쓰는 법은 안 다루고, 이런 컨셉으로 서비스를 차등화할 수 있다는 것만 기억하면 돼요.
{:.note}

 <mark class="mint"><strong>Payload Length (16 bits):</strong></mark> 헤더 길이는 고정이고 payload 길이만 바뀌니까, total length 대신 payload length를 적어요.

 <mark class="mint"><strong>Next Header (← Protocol):</strong></mark> protocol 필드를 대신하는 이름이에요.<br>
앞에서 protocol 필드를 전송 계층 프로토콜을 구분하는 식별자라고 했는데, 실제로는 네트워크 계층에 있는 걸 가리킬 때도 있어서 좀 이상했잖아요. 그래서 그냥 next header라고 부르기로 했대요.

 <mark class="pink"><strong>Hop Limit (← TTL):</strong></mark> Time-to-Live는 datagram이 살아 있는 시간이라는 은유라 재밌긴 한데, 홉 수 제한이라는 뜻을 정확하게 전달하진 못해요. 그래서 hop limit으로 바꿨어요.<br>
강의자료에 따르면 TTL은 원래 초 단위의 최대 수명이었지만, 라우터는 항상 적어도 1씩 줄여야 했대요.

**128비트 주소.** IPv6 주소 길이는 무려 **128비트**, IPv4의 **4배**예요!<br>
사람이 못 외울 정도로 키웠어요. 그만큼 전 세계에 호스트가 엄청 많이 깔릴 거라고 생각했고, 이번에 만들면 다시는 못 바꿀 거라는 위기감이 있었던 것 같아요.<br>
그래서 IPv6 헤더는 총 **40바이트**예요.

#### ② Next Header 체인: 옵션 대신 확장 헤더

![Next Header 체인](/assets/img/major/computer-network/2026-11-24-컴퓨터-네트워크-internet-protocol/internet-protocol-13.png)

IPv6 헤더 바로 다음에 TCP 데이터가 들어가면, next header에는 protocol 필드와 같은 값인 **6**을 써요.

그런데 헤더 길이가 고정이니까 IPv6에는 **옵션 개념이 없어졌어요.**<br>
옵션 비슷한 걸 쓰고 싶으면 next header로 **헤더를 하나 더 붙이는** 걸 허용해요. <mark class="mint">옵션을 정말 써야 하면 별도 계층을 하나 두는 것처럼 쓰라</mark>는 설계 의도가 보여요.<br>
그림 아래쪽처럼 IPv6 Header → Hop-by-Hop Options Header → Fragment Header → TCP 순으로 체인이 이어져요.<br>

#### ③ Fragmentation도 없앴어요

fragmentation은 어떤 경로를 흘러가다가 라우터가 어쩔 수 없이 쪼개는 상황이라고 했죠?<br>
쪼개야 하는 이유는 **MTU 제한** 때문이에요. 1500바이트 MTU를 쓰다가 600바이트 MTU인 쪽으로 가면, 보낸 사람은 1500바이트를 실어 보냈으니까 여러 개로 쪼개야 하는 상황이 생겨요.

IPv6를 만든 사람들은 "네트워크 성능이 이미 좋아졌는데 MTU 차이가 그렇게 크겠어? 필요하더라도 그걸 꼭 IPv6가 해야 해?"라고 생각했대요. 그래서 따로 **next header 부분에서 처리**하도록 설계했어요.

>IPv6에서는 라우터나 방화벽 같은 **중간 장비가 fragmentation을 못 해요.** 끝단 호스트만 IPv6 fragment 확장 헤더로 packet을 쪼갤 수 있어요.
{:.warn}

---

## Part 3. IPv4 Fragmentation

IPv4 포맷을 보면서 fragmentation이 개념적으로 중요하다고 했죠? 이제 그 부분을 자세히 볼게요!

### 3-1. MTU와 fragmentation

![작은 MTU 링크를 만나면 라우터가 쪼갠다](/assets/img/major/computer-network/2026-11-24-컴퓨터-네트워크-internet-protocol/internet-protocol-14.png)

인터넷에서 데이터는 호스트와 라우터를 거쳐서 최종 목적지로 가는데, 
각 네트워크, 각 링크에는 <mark class="pink"><strong>MTU</strong></mark>가 있어요.<br>
- MTU : 링크마다 한 번에 실을 수 있는 크기가 달라요 (maximum transmission unit)

그 링크에 한 번에 흘려보낼 수 있는 IP datagram의 크기가 정해져 있다는 뜻이에요.<br>
 가장 큰 link-level frame의 크기이고, 링크 종류마다 MTU가 달라요.

통신하는 두 컴퓨터는 각자 자기 링크의 MTU는 알 수 있으니까, 적어도 작은 값을 골라서 보내는 게 합리적이겠죠.<br>
문제는 <mark class="mint">경로에 있는 모든 링크의 MTU를 알 방법이 마땅치 않다</mark>는 거예요.<br>
하나하나 확인하는 방법을 만들 수는 있지만, 통신할 때마다 경로가 바뀌는데 매번 그걸 확인하느라 시간을 쓰는 건 비효율적이에요.

그래서 자기가 아는 정보로 packet을 만들어서 일단 보내요.<br>
그런데 어떤 라우터에서 다음 라우터로 가는 링크의 MTU가 packet보다 작으면? 한 번에 보낼 방법이 없으니까 **쪼개서 보내야** 해요.

쪼갠다는 건 packet 하나로 여러 개의 packet을 만든다는 뜻이에요.<br>
그런데 데이터를 보낼 때는 헤더를 붙여야 하니까, **조각마다 헤더를 다 붙여야** IP datagram으로서 네트워크를 흘러갈 수 있어요.<br>
이걸 라우터가 하는데, 이걸 <mark class="pink"><strong>IP fragmentation</strong></mark>이라고 해요. datagram 하나가 여러 개의 datagram이 되는 거예요.

---

### 3-2. Reassembly는 목적지에서만

합리적으로 생각하면, 어떤 링크에서만 MTU가 작아서 쪼개졌고 그 뒤로는 MTU가 계속 크다면 다음 라우터에서 다시 합치면 되지 않을까 싶잖아요?

하지만 인터넷에서는 **중간 라우터가 합치지 않아요.**<br>
쪼개진 걸 합치는 작업을 <mark class="pink"><strong>reassembly</strong></mark>라고 하는데, <mark>reassembly는 destination에서만 해요.</mark>

이유는 세 가지예요.
1. **조각들이 다른 경로로 갈 수 있어요.** datagram은 각자 독립적으로 처리된다고 했죠. 조각도 독립 datagram이라 서로 다른 라우터로 갈 수 있어요. 그러면 중간에서는 어디서 합칠지 정할 수가 없어요. 결국 다 같이 만나는 곳은 목적지뿐이에요.
2. **라우터가 상태를 기억해야 해요.** 합치려면 "ID x의 조각 1, 2는 왔고
3은 아직"을 메모리에 들고 기다려야 하는데, 이건 connectionless(라우터는 상태를 안 가진다) 원칙에 어긋나요.
3. **라우터 부담이 커져요.** 쪼갠 건 라우터 사정이지만, 되돌리는 일은 받는 쪽에서 잘 받아 처리하면 되니까 그쪽에 떠넘기는 게 합리적이에요.

fragment가 생긴 datagram은 IP 헤더 비트로 알 수 있어요. 앞에서 본 두 번째 줄의 **Identification, Flags, Fragment Offset** 세 필드예요.

- **Flags 첫 비트:** 안 써요.
- **Don't Fragment (DF):** 이 datagram은 쪼개면 안 되니까, MTU가 작은 곳을 지나야 하면 그냥 버려 달라는 뜻이에요. 보내는 쪽이 어떤 이유로 이 데이터가 쪼개지면 안 된다고 알릴 때 써요.
- **More Fragments (MF):** fragmentation에서 정말 중요해요. **1이면 이 조각이 맨 끝 조각이 아니고, 0이면 맨 마지막 조각**이에요.

---

### 3-3. 예시: 2400바이트 datagram, MTU 820바이트

![2400 B datagram의 fragmentation 예시](/assets/img/major/computer-network/2026-11-24-컴퓨터-네트워크-internet-protocol/internet-protocol-15.png)

호스트가 **2400바이트**짜리 IP datagram을 보냈다고 해 볼게요. 그림의 length는 total length예요.<br>

**쪼개지기 전.** length는 2400, ID는 x(identification에 아무 값이나 들어 있다는 뜻)예요.<br>
아직 안 쪼개졌으니까 MF는 0이고, offset도 따로 세팅할 이유가 없으니까 0이에요.<br>
그래서 <mark class="mint">MF와 offset이 둘 다 0이면 fragmentation이 안 일어난 packet</mark>이라는 걸 바로 알 수 있어요.

**MTU 820바이트 링크를 지날 때.** 첫 번째 조각을 820바이트, 두 번째 조각도 820바이트로 만들고, 애매하게 남은 걸로 마지막 조각을 만들어요.<br>
여기서 **헤더가 추가된다**는 걸 조심해야 해요! 이 예시는 IP 옵션이 없다고 가정하니까 헤더는 20바이트예요.

1. total length 820짜리 조각에 실제로 들어가는 데이터는 820 − 20 = **800바이트**예요. 두 번째 조각도 마찬가지예요. total length 필드엔 820이 적히고, 데이터는 800바이트가 들어가요.
2. 원본 datagram에도 20바이트 헤더가 붙어 있었으니까 실제 데이터는 2400 − 20 = **2380바이트**였어요.
3. 첫 번째, 두 번째 조각이 800바이트씩 나눠 먹었으니까, 마지막 조각의 데이터는 2380 − 2 × 800 = 2380 − 1600 = **780바이트**예요.
4. 그런데 세 번째 조각의 크기가 780은 아니에요! 헤더 20바이트를 더해야 하니까 length는 **800바이트**예요.

**Identification :** 세 조각은 같은 datagram에서 나왔으니까 identification이 모두 **x로 같아요.** 송장 번호가 같아야 같은 원본에서 쪼개졌다는 걸 알고 다시 합칠 수 있겠죠.

**MF flag :** 앞의 두 조각은 1, 맨 마지막 조각은 0이에요.<br>
그래서 reassembly를 하는 destination은 조각이 왔다고 바로 상위 계층에 올리지 않고, 뒤 조각까지 와야 마무리할 수 있다는 걸 알아요.

**Fragment offset :** 조각이 순서대로 온다면 MF의 1과 0만 보면 되겠지만, 실제로는 다른 경로로 오면서 **순서대로 안 올 수 있어요.**<br>
그래서 순서를 맞추기 위한 정보가 더 필요하고, 그게 offset이에요.<br>
<mark class="mint">offset은 원래 datagram의 데이터 부분(data portion)에서 이 조각이 어디에 있었는지</mark>를 저장해요.

---

### 3-4. Offset은 8로 나눈 값

문제는 offset 필드 크기가 애매하다는 거예요.<br>
flag 3비트 때문에 fragment offset은 **13비트**밖에 없어요. 반면 IP datagram은 16비트를 꽉 채워서 65,535바이트까지 보낼 수 있죠.<br>
그래서 TCP의 header length 필드처럼 테크닉을 써요. <mark>실제 위치를 8로 나눠서 적어요.</mark> 3비트만큼 right shift하는 거예요.

- 첫 번째 조각: payload의 0번째 위치 → 0 ÷ 8 = **0**
- 두 번째 조각: 800번부터 시작 → 800 ÷ 8 = **100**
- 세 번째 조각: 1600번부터 시작 → 1600 ÷ 8 = **200**

| | length | ID | MF | offset |
| --- | --- | --- | --- | --- |
| 원본 | 2400 | x | 0 | 0 |
| 조각 1 | 820 | x | 1 | 0 |
| 조각 2 | 820 | x | 1 | 100 |
| 조각 3 | 800 | x | 0 | 200 |

정리하면 이렇게 나와용. 깔끔!<br>
필드를 어떻게 해석하는지 정확히 알아야 fragment 문제가 나왔을 때 정확히 답할 수 있어요. 교수님도 이렇게 자세하게 설명한 건 처음이라고 하셨어요.

이런건 문제로 풀어봐야 머리속에 저장 되겠죠?

{% include quiz-ip-fragmentation.html %}

---

### 3-5. 한 번 더 쪼개지는 경우

![조각이 다시 쪼개지는 경우](/assets/img/major/computer-network/2026-11-24-컴퓨터-네트워크-internet-protocol/internet-protocol-16.png)

문제를 더 어렵게 만들면, 어떤 링크에서 datagram을 세 조각으로 쪼갠 다음 그중 하나가 또 쪼개지는 상황도 있을 수 있어요. 이때도 같은 방법으로 처리하면 돼요.<br>
 예시에서는 4020바이트 datagram(데이터 0000–3999)이 1420, 1420, 1220바이트 세 조각(offset 000, 175, 350)으로 나뉘고, 두 번째 조각이 다시 820바이트짜리 2.1(데이터 1400–2199, offset 175)과 2.2로 나뉘어요.<br>
<mark>다시 쪼개도 offset은 원본 데이터 기준이에요!</mark><br>
그림의 2.2(620바이트, MF 1, offset 275)는 슬라이드에 값이 없어서 같은 규칙으로 직접 계산해 본 거예요.


---

## Part 4. IPv4 Options


 
TCP처럼 IP도 헤더에 옵션을 붙일 수 있고, 최대 40바이트까지 넣을 수 있어요. TCP처럼 처리 때문에 32비트 배수로 늘어나도록 패딩을 넣는 부분도 있고요.

### 4-1. IPv4 옵션은 사실상 안 쓰여요

TCP 옵션은 실제 현업에서 쓰여요. window scaling, MSS, timestamp 옵션 같은 걸로 TCP의 여러 문제를 해결하죠.<br>
반면 <mark>IPv4 옵션은 대부분 지금 안 쓰여요.</mark> 쓸 수 없는 인터넷 환경이 돼 버렸어요.

옵션 필드에 이상한 정보를 실어서 공격하는 일이 실제로 많이 벌어졌기 때문이에요.<br>
기업 네트워크 같은 곳을 지키려고 특정 위치에서 트래픽을 감시하는 **방화벽**이 "IP 옵션이 붙어 있어? 못 지나가!" 하고 막아 두는 경우가 많아서, 사람들이 아예 옵션을 붙여 보내는 걸 포기했어요. ㅜㅜ


그래서 개념만 체크할게요. 그림 위쪽 두 개(No operation, End of option)는 패딩용이니까 넘어가요.

---

### 4-2. 기본 옵션 여섯 가지
![교과서의 기본 IPv4 옵션](/assets/img/major/computer-network/2026-11-24-컴퓨터-네트워크-internet-protocol/internet-protocol-27.png)

교과서에 나오는 기본 옵션은 위 그림처럼 **여섯 개**예요.<br>
1바이트짜리 2개(NOP, EOP)와 여러 바이트짜리 4개(record route, strict source route, loose source route, timestamp)로 나뉘어요.<br>
여러 바이트짜리 4개는 다시 **기록**(record route, timestamp)과 **경로 지시**(strict, loose source route)로 묶으면 쉬워요.<br>


#### ① No operation, End of option

둘 다 **Type 1바이트만** 있는 옵션이에요. Length도 Value도 없어요.

- <mark class="pink"><strong>No operation (NOP, Type 1):</strong></mark> 옵션 **사이**에 넣어서 다음 옵션이 4바이트 경계에서 시작하게 맞춰요. 예를 들어 7바이트 옵션 뒤에 NOP 1바이트를 넣으면 8바이트가 돼서, 다음 옵션이 새 줄 맨 앞에서 시작해요. 여러 개 넣어도 돼요.
- <mark class="pink"><strong>End of option (EOP, Type 0):</strong></mark> 옵션 **맨 끝**에 한 번 넣어서 "옵션 여기서 끝"을 표시해요. 남은 칸은 padding이에요. Type이 0이라서 남은 칸을 그냥 0으로 채우면 그게 곧 EOP가 돼요.

결국 둘 다 헤더 길이를 **4의 배수**로 맞추려고 있는 거예요. IHL이 4바이트 단위니까요.

#### ② Record route

<mark class="mint">내가 보낸 datagram이 어떤 라우터들을 거쳐 갔는지 옵션에 적어 달라</mark>는 기능이에요.<br>
보내는 쪽이 빈 주소 칸을 여러 개 붙여서 보내면, 지나가는 라우터마다 빈칸 하나에 자기 IP 주소(내보내는 쪽 인터페이스 주소)를 적어요.

- **Type = 7**(`0 00 00111`)이에요. Copy = 0이라 쪼개지면 첫 조각에만 붙어요.
- **Pointer**는 다음에 주소를 적을 칸의 위치예요. 처음엔 4이고, 라우터가 하나 적을 때마다 4씩 늘어요(4 → 8 → 12 → 16).
- 옵션 칸 최대 40바이트에서 Type, Length, Pointer 3바이트를 빼면 37바이트라서, 4바이트 주소는 **최대 9개**까지만 들어가요.

 평균 라우터 홉 수가 15 정도라서, 9개로는 경로가 다 안 적혀서 그다지 쓸모가 없대요.<br>
그리고 기록은 packet 헤더 안에 쌓여서 **destination**에 도착하니까, source는 destination이 돌려주지 않으면 볼 수가 없어요. 그래서 **traceroute는 이 옵션을 안 쓰고**, TTL을 1씩 늘려 보내면서 라우터들이 돌려주는 ICMP를 모으는 방법을 써요(2-3 ④).

참고로 2017년에 "The Record Route Option is an Option!"이라는 논문이 나왔어요. 측정해 보니 지원하는 라우터가 꽤 많아서, 목적지 가까이에서 측정하면 아직 쓸모가 있다고 주장한대요.

![Strict·loose source route와 timestamp](/assets/img/major/computer-network/2026-11-24-컴퓨터-네트워크-internet-protocol/internet-protocol-17.png)

#### ③ Strict source route

datagram을 보내는 쪽이 "이러이러한 라우터를 거쳐 갔으면 좋겠어요"라고 옵션에 적고, 그걸 따라가게 하는 옵션이에요.<br>
<mark>이 옵션이 없으면 각 라우터가 다음 홉을 어디로 할지 판단하는 게 IP의 기본 동작이에요.</mark> 그러니까 source route는 "경로는 라우터가 정한다"는 원칙의 예외예요.

- 최소 지연이나 최대 throughput처럼 원하는 성격의 경로를 고를 수 있어요.
- 보내는 쪽 목적에 더 안전하거나 믿을 만한 경로를 고를 수 있어요.

<mark class="pink"><strong>Strict source route</strong></mark>(Type 137)는 정한 라우터들을 안 거치면 보내는 걸 포기하라는 뜻이에요. 목록의 라우터는 **전부** 거쳐야 하고, 목록에 **없는** 라우터는 방문하면 안 돼요. 이 라우터를 안 거쳤다면 이상한 행동이라는 걸 알 수 있으니까 보안 쪽으로 쓸 수 있어요.

동작이 재밌어요. 라우터는 홉마다 **destination 주소 칸을 목록의 다음 주소로 바꿔 끼워요.**<br>
그래서 이 옵션을 쓰면 destination 주소가 처음부터 끝까지 그대로 있지 않고, 다음에 거칠 라우터 주소로 계속 바뀌어요. 마지막 홉에서야 진짜 목적지 주소가 들어가요.<br>
Copy 비트는 1이에요. 조각들도 각자 같은 경로를 따라가야 하니까 모든 조각에 복사돼요.

#### ④ Loose source route

<mark class="pink"><strong>Loose source route</strong></mark>(Type 131)는 목록에 있는 라우터는 **꼭** 거치되, 그 사이에 다른 라우터도 거쳐도 돼요.<br>
strict가 "이 길로만 가"라면, loose는 "이 경유지들은 꼭 들러"예요.

다만 source route는 보내는 쪽이 경로를 마음대로 정할 수 있어서, 방화벽을 우회하거나 출발지를 속이는 공격에 쓰이기 좋았어요. 그래서 방화벽들이 가장 먼저 막는 옵션이 됐어요.

#### ⑤ Timestamp

각 라우터가 packet을 처리한 시각을 적어 달라는 옵션이에요(Type 68).<br>
시각은 **세계 표준시 자정부터 지난 밀리초**로 적고, 이걸로 라우터에서 라우터까지 걸린 시간을 짐작할 수 있대요. 칸이 모자라서 못 적은 라우터 수는 **overflow** 칸에 세요.

flag 값에 따라 적는 방식이 달라요.
- **flag = 0:** 라우터마다 **시각만** 적어요.
- **flag = 1:** 라우터마다 **내보내는 쪽 IP 주소와 시각**을 같이 적어요.
- **flag = 3:** source가 **IP 주소를 미리 정해 줘요.** 라우터는 자기 들어오는 쪽 주소와 같으면 그 칸에 내보내는 쪽 주소와 시각을 적어요.

그런데 이건 **별로 의미가 없어요.** 왜일까요?

우리가 가진 시계가 다 정확한 시간을 가리킬까요? 사람마다 시계 정확도가 다르잖아요. 그러니 각자의 시계로 적은 시간이 의미 있는 정보라고 보기는 힘들어요.<br>
이걸 해결하려면 경로에 있는 **모든 라우터의 시각을 동기화**하는 기능이 필요한데, 이건 비용이 꽤 커요.<br>
그래서 timestamp는 쓸 만한 옵션이 될 수 없는 거예요.

반면 **TCP의 timestamp 옵션**은 쓸 만해요.<br>
양 끝의 두 컴퓨터만 관여하니까, 둘 사이에 시간 차이가 있으면 딱 그만큼 일정하게 차이가 나겠죠. 그걸 보정하는 방법을 만들면 되니까, 완전히 정확하지 않아도 쓸모 있게 쓸 수 있어요.

>**IP timestamp vs TCP timestamp 헷갈리지 않기**
> <br>IP는 경로상의 여러 라우터 시계가 제각각이라 의미가 없고, TCP는 양 끝 두 컴퓨터만 관여해서 차이를 보정할 수 있어요.
{:.warn}

---

## Part 5. IP Addressing (1)

이제 IP에서 아주 중요한 **addressing**, 즉 IP에 주소를 매기는 방법으로 넘어갈게요!<br>

### 5-1. IPv4 주소 표기

#### ① dotted-decimal notation

![dotted-decimal notation과 2진수 변환](/assets/img/major/computer-network/2026-11-24-컴퓨터-네트워크-internet-protocol/internet-protocol-18.png)

IPv4 주소는 헤더에 적을 수 있는 **32비트 non-negative integer**예요.<br>
사람이 비트로 외우기는 너무 힘드니까 **8비트씩 끊어서 점을 찍고 십진수로** 바꿔 써요.<br>
점을 찍은 네 개의 수라서 dotted-quad라고도 하지만, 더 많이 쓰는 말은 <mark class="pink"><strong>dotted-decimal notation</strong></mark>이에요. 컴퓨터 분야에서 이 말을 들으면 바로 IP 주소를 떠올려야 해요!

각 칸은 8비트니까 **0~255** 사이 값이에요. 256.으로 시작하는 IP 주소는 있을 수가 없어요. 입력한 주소가 진짜 IP 주소인지 이 범위로 확인할 수 있어요.<br>


#### ② 잘못된 주소 찾기, 16진수 표기

더 실용적인 건 **잘못 입력된 dotted decimal 주소를 찾는 것**이에요.<br>
웹사이트에 "IP 주소를 입력하세요" 폼을 만든다면, 입력값이 맞는지 확인하는 로직을 짜야 할 일이 생기니까요.

- **111.56.045.78:** 045처럼 **leading zero**를 괜히 붙이면 안 돼요. 사용자 입력에서는 허용해 줘야 할 수도 있지만, dotted decimal에 맞는 표기는 아니에요.
- **221.34.7.8.20:** 십진수가 5개예요. 4바이트를 넘어요.
- **75.45.301.14:** 301처럼 **255를 넘는 값**이 들어가면 안 돼요.
- **11100010.23.14.67:** 2진수랑 10진수를 섞어 쓴 것 같아요. 그럼 안돼용

---

### 5-2. IPv6 주소 표기

![IPv6 주소 줄여 쓰기](/assets/img/major/computer-network/2026-11-24-컴퓨터-네트워크-internet-protocol/internet-protocol-19.png)

IPv6 주소는 **128비트 non-negative integer**라서 공간이 IPv4의 4배예요. 그러다 보니 표기법도 복잡해졌어요.

IPv4와 다른 표기라는 걸 알려 주려고 **block**이라는 단위로 나열하고, block 사이는 **colon**(:)으로 구분해요. MAC 주소도 colon을 쓰지만 길이가 달라서 구분할 수 있어요.<br>
128비트를 16진수로 나열하니까 4자리 block이 **8개** 나와요. 예: 5f05:2000:80ad:5800:0058:0800:2023:1d71

주소 쓸 때마다 이걸 다 쓰느라 1분씩 버리면 끔찍하니까, 줄여 쓰는 규칙이 있어요.

- <mark class="pink"><strong>규칙 1. leading zero 생략:</strong></mark> 각 block의 맨 앞 0은 안 써도 틀린 게 아니에요. 0058은 58로, 0800은 800으로 쓸 수 있어요. → 5f05:2000:80ad:5800:58:800:2023:1d71
- <mark class="pink"><strong>규칙 2. 0인 block은 ::로 생략:</strong></mark> 0으로 된 block 7개 뒤에 1이 있으면 **::1**로 줄여요. 2001:0db8:0:0:0:0:0:2처럼 앞에 block 2개, 가운데 0 block 5개, 마지막에 2가 있으면 **2001:db8::2**로 써요.

>**::는 주소 하나에 한 번만!**
> <br>데이터 block, 0 block들, 데이터 block, 또 0 block들이 섞여 있다고 해 볼게요. 한쪽은 0 block이 2개, 다른 쪽은 3개인데 양쪽을 다 ::로 줄이면, 어느 쪽이 2개를 줄인 건지 알 수가 없어요. 
{:.warn}

**IPv4-mapped IPv6 address.** IPv4 주소를 워낙 많이 쓰니까, IPv6에서도 쓸 수 있게 주소 체계에 대응시켜 둔 거예요.<br>
colon 두 개, ffff, colon 다음, 마지막 32비트에 IPv4의 dotted decimal을 적어요. 예: **::ffff:10.0.0.1**. 이렇게 쓰면 IPv4 주소를 IPv6 컴퓨터에서 쓸 수 있게 세팅한 거라고 이해하면 돼요.

**IPv4-compatible IPv6 address.** 예: ::0102:f001 == ::1.2.240.1. 이것도 IPv4랑 대응시킨 주소 체계라고 알면 충분해요.

**포트 번호와 같이 쓸 때.** 웹 브라우저나 VS Code에서 192.168.0.1:5000처럼 쳐 본 적 있으시죠?<br>
dotted decimal은 colon으로 IP 주소와 포트 번호를 구분할 수 있지만, IPv6는 주소 안에 colon이 있어서 구분이 안 돼요.<br>
그래서 귀찮지만 **대괄호**를 넣어서 써요. 예: http://[2001:db8::2]:443/

---

### 5-3. Classful addressing

#### ① 처음의 주소 배정 방식

지금까지는 주소를 어떻게 쓰고 몇 비트를 쓰는지만 봤어요.<br>
그런데 addressing에서는 이 주소를 **네트워크와 호스트에 어떻게 나눠 줘서 쓰는지**도 중요해요. 이 방식은 인터넷 역사에서 두세 번 바뀌었고, **그 흐름을 다 기억하는 걸** 추천하셨어요.

>32비트 주소 = 네트워크 번호 + 호스트 번호이고, 기관은 네트워크 번호를 받아서 호스트 번호를 직접 나눠 줘요. 클래스는 그 둘의 경계선 위치를 정하는 규칙이에요.
> <br>택배 기사님은 일단 101동만 보고 찾아가고, 몇 호인지는 그 동에 도착해서 찾잖아요. 인터넷 라우터도 똑같아요.

제일 처음 쓰인 방식이 <mark class="pink"><strong>classful addressing</strong></mark>이에요. 32비트 주소를 **5개의 클래스**로 나눠서 나눠 줘요.

![Classful addressing](/assets/img/major/computer-network/2026-11-24-컴퓨터-네트워크-internet-protocol/internet-protocol-20.png)

**클래스 구분하는 법.** 네트워크에서는 8비트를 octet이라고도 한다고 했죠.<br>
big-endian 순서로 앞에서부터 적었을 때, <mark class="mint">첫 번째 바이트만 보고 클래스를 알 수 있게</mark> 되어 있어요.

- **클래스 A:** 첫 바이트의 맨 앞 비트(MSB, Most Significant Bit)가 **0**. 맨 앞이 0인 8비트 수는 0부터 127까지, 총 128개예요.
- 나머지 클래스는 무조건 MSB가 1이고, 그다음 비트로 구분해요.
- **클래스 B:** 앞 두 자리가 **10**. 10000000 = 128부터 10111111 = 191까지.
- **클래스 C:** 앞 세 자리가 **110**. 192부터 223까지.
- **클래스 D:** 앞 네 자리가 **1110**. (224–239)
- **클래스 E:** 앞 네 자리가 **1111**. (240–255) 클래스가 5개뿐이라 여기서 더 안 내려가요.

#### ② netid와 hostid

클래스가 중요한 이유는, classful addressing에서 주소를 나눠 줄 때 <mark class="mint">네트워크가 쓰는 부분과 호스트가 쓰는 부분의 경계</mark>를 클래스로 정하기 때문이에요.<br>
앞부분이 <mark class="pink"><strong>network ID</strong></mark>(netid), 뒷부분이 <mark class="pink"><strong>host ID</strong></mark>(hostid)예요.

인하대학교가 네트워크를 하나만 만든다고 생각해 볼게요.<br>
같은 기술을 쓰고 특정 관리자가 관리하는 네트워크가 인터넷에 하나 있다면, 다른 기업이나 학교랑 구분할 **네트워크 식별자**가 필요하겠죠?<br>
이걸 주소 체계 안에서 처리하려고, 주소의 **앞부분을 네트워크 주소**로 만들어 두고 인하대라면 network ID가 다 같은 주소로 시작하게 한 거예요.

문제는 기관마다 컴퓨터 수가 다르다는 거예요. 그래서 그걸 고려해서 클래스를 나눴어요.

| 클래스 | netid | hostid | 네트워크(블록) 수 | 블록당 주소 수 |
| --- | --- | --- | --- | --- |
| A | 첫 1바이트 | 3바이트 | 128 | 16,777,216 |
| B | 앞 2바이트 | 2바이트 | 16,384 | 65,536 |
| C | 앞 3바이트 | 1바이트 | 2,097,152 | 256 |

- **클래스 A:** network ID가 첫 바이트예요. 0~127만 쓸 수 있으니까 전 세계에 많아 봤자 128개예요. 대신 각 기관은 host ID로 무려 3바이트를 마음대로 쓸 수 있어요. 
- **클래스 B:** 중간 사이즈예요. 앞 2바이트가 network ID이고, 첫 바이트 범위 안에서 두 번째 바이트 8비트는 마음대로 쓸 수 있으니까 2^8 × (첫 바이트 범위의 개수)만큼 network ID가 있어요. 각 기관은 16비트, 최대 6만여 개의 주소를 쓸 수 있어요.
- **클래스 C:** 3바이트를 network ID로 쓰니까 네트워크 개수는 엄청 많지만, 네트워크마다 들어갈 수 있는 호스트는 200여 개(2^8 = 256)밖에 안 돼요.

host ID를 많이 받아야 하는 기관은 별로 없을 거라고 생각해서, 기관 크기를 고려해 **차등적으로 자원을 나눠 준** 거예요.

**클래스 D와 E.** 클래스 E는 나중에 쓸 일이 있으면 쓰려고 만들어 둔 주소라 나눠 주지 않았어요.<br>
클래스 D는 **multicast 주소**로 쓰여요. 특정 그룹의 호스트들에게 같은 데이터를 동시에 보내고 싶을 때 multicast로 보내는데, 그 그룹을 가리킬 주소가 필요하잖아요.<br>
IPTV처럼 같은 아파트에서 같은 채널을 보는 사람이 여럿이면 multicast로 보낼 수 있어요. 

#### ③ Classful 라우팅과 network mask

![Network mask와 AND](/assets/img/major/computer-network/2026-11-24-컴퓨터-네트워크-internet-protocol/internet-protocol-21.png)

classful addressing을 쓰는 인터넷에서 라우터는 주소의 **네트워크 주소 부분**을 확인해야 해요.<br>
개별 호스트가 어디 있는지 찾아가려면 인터넷의 모든 호스트 주소를 표로 저장해야 하니까 메모리가 터지거든요.

네트워크와 호스트 부분을 나눠 쓰면, network ID는 결국 **지역**을 말해요. 서울, 인천, 부산, 광주처럼요.<br>
그러니 거기로 가는 링크가 어디인지만 표에 적어서 다음 라우터에 넘기고, 이걸 반복하면 최종 목적지에 갈 수 있어요.<br>
마지막에 그 네트워크에 도착하면 라우터가 관여하지 않고 로컬하게 처리하면 되고요.

그래서 routing process는 destination 주소에서 **네트워크 주소 부분을 뽑아내는** 알고리즘이 돼요.<br>
forwarding table 엔트리에는 네트워크 주소와, 그 주소일 때 packet을 보낼 포트(인터페이스) 번호가 적혀요.

이걸 빠르게 하려고 복잡하게 프로그래밍하지 않고 <mark class="pink"><strong>network mask</strong></mark>를 써요.

1. destination 주소의 첫 비트가 1이에요 → 클래스 A는 아니에요.
2. 두 번째 비트가 0이에요 → **클래스 B**예요.
3. 클래스 B면 network ID는 **상위 16비트**예요.
4. 32비트 중 앞 16비트를 1, 나머지를 0으로 채운 값과 **AND** 연산을 하면 앞부분 주소만 쏙 뽑아낼 수 있어요.

>classful addressing에서는 **주소 안에 클래스 정보가 있으니까** 라우터가 그걸 보고 맞는 mask(A는 255.0.0.0, B는 255.255.0.0, C는 255.255.255.0)를 골라서 네트워크 주소를 계산해요.
{:.note}

#### ④ Classful addressing의 문제

![Classful addressing의 낭비](/assets/img/major/computer-network/2026-11-24-컴퓨터-네트워크-internet-protocol/internet-protocol-22.png)

기관마다 호스트 수가 다르니까 세 단계로 나눠서 자원을 나눠 주자는 건 방법으로는 훌륭해요.<br>
문제는 **너무 과하다**는 거예요. 이 기술이 70, 80년대에 만들어졌다는 걸 생각하면 더 그래요.<br>
전 세계 128개 정도의 네트워크가 각각 1,600만 대 넘게 처리하도록 설계된 반면, 200만 개 정도의 네트워크는 고작 250여 개 주소만 쓸 수 있어요.<br>
클래스 A와 B 블록은 상당수가 낭비되고, 클래스 C 블록이 딱 맞을 만큼 작은 기관은 그렇게 많지 않대요.

처음에는 인터넷에 붙은 네트워크가 미국 대학이나 기관밖에 없었으니까 개념만 만들어서 적당히 나눠 주면 됐겠지만, **초창기에 잘못 나눠 줬어요.**<br>
전 세계 IPv4 주소를 기관별로 얼마나 쓰고 있는지 2차원으로 그린 지도(CAIDA, 2007)가 있는데, MIT, Apple, HP, 통신사 같은 곳이 눈에 보일 정도로 주소를 많이 갖고 있어요. 👀

MIT는 학생이 많긴 하겠지만 클래스 A 주소 하나를 갖고 있는 걸로 보여요. 아무리 컴퓨터가 많아도 1,600만 대는 아닐 텐데 클래스 A를 받은 거예요.<br>
인터넷 초창기에 "우리는 클래스 A 가져갈게~" 하고 **먼저 선점**했고, 그걸 계속 갖고 있는 거죠.<br>
클래스 A는 128개밖에 없으니까, 이렇게 잘못 나눠 주면 전 세계 인터넷에서 쓸 수 있는 실제 호스트 수가 줄어들 수밖에 없어요.

<mark class="mint">인하대학교는 어떤 클래스일까요?</mark><br>
nslookup으로 inha.ac.kr의 IP 주소를 조회해 보면 **165.246**으로 시작해요. 165는 128~191 사이니까 **클래스 B**예요!<br>
인하대가 비교적 일찍 인터넷을 시작해서 중간 사이즈 주소를 받았고, 그래서 수만 대의 컴퓨터를 같은 네트워크 주소로 설정할 수 있어요.<br>

>**IPv4 주소는 희소 자원이에요.** 32비트라 전 세계에 약 43억 개뿐이에요. 그래서 주소를 **돈으로 사고파는** 상황까지 생겼어요. 구글이 IPv4 주소 블록을 사들이기도 하고, 주소를 엄청 가진 MIT가 일부를 다른 회사에 팔기도 했대요.
{:.note}

---

### 5-4. Subnet addressing (Subnetting)

#### ① subnetting이 필요한 이유

![Subnetting](/assets/img/major/computer-network/2026-11-24-컴퓨터-네트워크-internet-protocol/internet-protocol-23.png)

classful addressing에서 끝나지 않고 다음 단계가 있어요. <mark class="pink"><strong>subnet addressing</strong></mark>, 줄여서 **subnetting**이에요(RFC 950).<br>
네트워크를 직접 설정해 본 적이 있다면 subnet mask를 넣어 본 적이 있을 텐데, 그거랑 연결해서 생각하면 이해가 쉬워요.

클래스 B 주소를 가진 인하대학교를 생각해 볼게요.<br>
규모가 크고 건물마다 컴퓨터가 있어요. 데이터 링크 계층 기술로 연결할 수도 있지만, 규모가 크면 **서로 다른 데이터 링크 기술**로 연결해야 하는 상황이 생겨요.<br>
그러면 인터넷의 정의에 따라 이들은 **서로 다른 네트워크**로 구분돼야 하고, 원래대로라면 network ID를 따로 받아야 운영할 수 있어요.<br>
그런데 network ID는 귀한 자원이라 마음대로 받을 수 있는 상황이 절대 아니에요.

그래서 클래스 B처럼 수만 대를 쓸 수 있는 곳에서는, <mark class="mint">네트워크 주소는 그대로 두고 host ID 부분을 다시 나눠서</mark> 처리하는 기술이 필요해요. 그게 subnet addressing이에요.<br>

subnet addressing은 **그 기관의 라우터만 조금 고쳐서** 동작하게 만든 패치 기술 같은 거예요. host ID 부분을 **subnet ID와 host ID**로 나눠 써요.<br>
인터넷 바깥으로 나갈 때는 network ID만 보면 되니까 기존 시스템과 호환되고, 인하대 내부 라우터만 subnet ID를 지원해서 세밀하게 처리하면 돼요.

>앞에서는 인천, 서울 같은 권역 단위로 처리했다면, subnetting은 인천 안에서 배송할 때 미추홀구, 연수구처럼 나눠서 처리하는 거예요. 전국 물류센터는 "인천행"만 알면 되고, 구 단위 분류는 인천 지역 센터만 하는 거죠.

#### ② Subnet mask

![Subnet mask와 prefix 표기](/assets/img/major/computer-network/2026-11-24-컴퓨터-네트워크-internet-protocol/internet-protocol-24.png)

subnet mask를 지원하는 라우터에는 네트워크를 설정할 때마다 <mark>반드시 subnet mask를 적어 줘야 해요.</mark><br>
classful addressing에서는 network mask를 설정할 필요가 없었어요. 주소를 보면 클래스를 알고, 클래스를 알면 mask를 바로 알았으니까요.<br>
하지만 <mark class="pink"><strong>subnet mask</strong></mark>는 몇 비트를 subnet에 쓸지 알려 줘야 하니까 꼭 적어야 해요.

적는 방법은 network mask랑 비슷해요.<br>
클래스 B 주소에서 아랫부분 중 **7비트를 subnet ID**로 쓰고 싶다면, 상위 23비트(16 + 7)를 1, 나머지를 0으로 채운 값을 써요.<br>
편하게 **슬래시(/) 뒤에 1로 채워진 비트 수**를 적어서 **/23**으로 쓰고, dotted decimal로는 255.255.254.0이에요.<br>
IPv4에서는 dotted decimal 표기가 널리 쓰였지만 요즘은 이런 **prefix length** 표기가 더 흔하대요.

**Windows 설정에서 보는 subnet mask.** 네트워크 설정에서 IP를 수동으로 설정하는 화면을 보면 IPv4 주소랑 같이 subnet mask를 적는 칸이 있어요.<br>
대부분 환경에서 클래스 C처럼 주소를 나눠 주는 경우가 많아서 **255.255.255.0**을 맨날 치게 되는데, 그게 나오는 이유가 바로 이거였어요! 오 이제 알겠다.

#### ③ Subnet addressing에서의 라우팅

![기관 하나, subnet 둘](/assets/img/major/computer-network/2026-11-24-컴퓨터-네트워크-internet-protocol/internet-protocol-25.png)

subnet 주소도 **AND 연산**으로 알아내요.<br>
그래서 subnet addressing을 지원하는 라우터는 네트워크 주소뿐 아니라 **subnet 주소를 뽑아내는 기능**까지 있어야 실제로 찾아갈 다음 홉을 계산할 수 있어요.<br>
라우팅 과정은 classful addressing이랑 거의 같고, network mask 대신 subnetwork mask를 쓸 뿐이에요.

예를 들어 128.32.1.14를 /24 mask와 AND하면 subnet 주소 128.32.1.0이 나와요.<br>
그림처럼 어떤 기관의 라우터는 **밖으로 나갈 때는 네트워크 주소(128.32)를 기준**으로 처리하고, **안에서는 세 번째 자리까지** 써서 subnet을 구분해요.<br>

#### ④ Subnet 그림으로 보기

![Subnet 그림으로 보기](/assets/img/major/computer-network/2026-11-24-컴퓨터-네트워크-internet-protocol/internet-protocol-26.png)

실제로 한 기관에서 네트워크를 만들면 subnet이 어떻게 나뉠까요?<br>
기관이 라우터 하나로 인터넷에 연결되는데 건물이 3개 있다고 해 볼게요. 케이블을 길게 뽑은 다음 건물 안에서는 Ethernet switch 같은 걸로 연결해요.<br>
케이블이 길고 따로 만들어지니까 보통은 layer 2 기술로 독립적으로 구성해요. 똑같은 Ethernet을 쓸 수도 있지만, 만드는 사람 입장에서는 **따로인 것처럼** 다루고 싶어지거든요.

그리고 subnet addressing으로 주소를 나눠 줘요.<br>
그림 왼쪽처럼 223.1.1.x, 223.1.2.x, 223.1.3.x가 각각 별도의 subnet이 되어서, **하나의 네트워크가 세 개의 subnet**으로 나뉘어요.<br>
정확한 건 라우터에 설정된 subnet mask를 봐야 알지만, 이 그림에서는 주소의 세 번째 자리가 다른 걸 보고 짐작할 수 있어요.

subnet은 <mark class="mint">중간에 라우터를 거치지 않고 물리적으로 서로 닿을 수 있는 인터페이스들</mark>이에요.<br>
각 인터페이스를 호스트나 라우터에서 떼어 냈을 때 생기는 고립된 섬 하나하나가 subnet이에요. 
같은 subnet의 기기는 상위 비트(subnet part)가 같고,
나머지 하위 비트가 host part예요.

**라우터 사이 링크도 subnet이에요.**<br>
실제로 적용해 보면 좀 이해가 안 되는 부분도 나와요. 라우터 3개가 있는 기관에서 라우터끼리 point-to-point로 연결하면, 거기에 컴퓨터가 하나도 없어도 **subnet으로 관리**해야 해요.<br>
그림 오른쪽에서 subnet 개수를 세라고 하면 **6개**예요(223.1.1/24, 223.1.2/24, 223.1.3/24, 223.1.7/24, 223.1.8/24, 223.1.9/24). 

>**subnet mask의 한계**
> <br>그림을 보면 모든 subnet이 **24비트 subnet mask**를 써요. 라우터 사이 링크에는 컴퓨터가 없는데도 /24 하나를 통째로 차지해서, 그 주소를 다른 곳에 못 쓰게 만들어요. 이게 subnet mask 기술의 문제점이래요.
{:.warn}

주소 표기부터 subnet mask까지, 이것도 문제로 한 번 풀어보고 가요!

{% include quiz-ip-address.html %}

---

## 요약

이번 글에서는 네트워크 계층의 큰 그림을 다시 잡고, IP의 서비스와 헤더, fragmentation과 옵션, 그리고 IPv4 주소를 쓰고 나눠 주는 방법(classful addressing과 subnetting)까지 쭉 훑어봤어요.<br>
길었다...! 👏🏻👏🏻

| 단계 | 핵심 아이디어 |
| --- | --- |
| 네트워크 계층 | 호스트에서 호스트까지 배송, 모든 호스트와 라우터에 있다 |
| Forwarding vs Routing | 교차로 하나 통과(local) vs 출발지–목적지 경로 계획(network-wide) |
| Data plane vs Control plane | 라우터 안의 forwarding vs 라우터들 사이의 경로 결정 |
| Per-router vs SDN | 각 라우터가 분산 알고리즘 vs 원격 컨트롤러가 테이블 설치, 데이터 센터에서 성공 |
| 서비스 모델 | 개별 datagram(도착, 지연) vs flow(순서, 최소 대역폭, packet 간격), QoS |
| 서비스 모델 비교 | 인터넷 best effort는 보장 없음, ATM CBR·ABR, IntServ(죽음)·DiffServ(기업망) |
| Best effort의 성공 | 단순함, 대역폭 공급, CDN 복제, 혼잡 제어 |
| IP 서비스 | unreliable, connectionless, datagram (TCP의 정반대) |
| IPv4 헤더 | 20~60B, 최대 65,535B, IHL × 4, ToS는 안 외워도 됨 |
| Fragmentation 필드 | Identification(송장 번호), DF·MF flag, Fragment Offset |
| TTL·Protocol·Checksum | 홉마다 −1 후 0이면 버림(루프 방지, 권장 64), 역다중화, 헤더만 검사 |
| IPv6 헤더 | 고정 40B, 128비트 주소, flow label, next header, hop limit, checksum·fragmentation 제거 |
| Fragmentation | MTU보다 크면 라우터가 쪼개고, 조각마다 헤더, reassembly는 destination에서만 |
| Fragmentation 계산 | 데이터 = length − 20, 마지막 조각 length에 헤더 더하기, offset = 바이트 위치 ÷ 8, MF는 마지막만 0 |
| IPv4 옵션 | 최대 40B, 방화벽 때문에 사실상 안 씀, record route·source route(strict/loose)·timestamp(시계 동기화 문제) |
| IPv4 주소 | 32비트, dotted decimal, 각 칸 0~255, 2진수 ↔ 10진수 변환, 잘못된 표기 찾기 |
| IPv6 주소 | 128비트, 16진수 block 8개, leading zero 생략, ::, IPv4-mapped, 포트는 대괄호 |
| Classful addressing | 첫 바이트로 클래스 구분(A 0–127, B 128–191, C 192–223), netid·hostid, network mask와 AND |
| Classful의 문제 | A·B 낭비, 초창기 선점, IPv4는 희소 자원 |
| Subnetting | hostid를 subnet ID + host ID로, 기관 내부 라우터만 수정, subnet mask(/23, 255.255.255.0) 필수 |
| Subnet | 라우터 없이 닿는 인터페이스들의 섬, 라우터 간 링크도 subnet, 모두 /24면 주소 낭비 |

[중요한것!]

1. 네트워크 계층의 두 기능, **forwarding과 routing의 차이**
2. IP 서비스는 **unreliable, connectionless, datagram**
3. **IPv4 헤더 필드 위치**(빈칸 채우기 정도)와 **TTL이 왜 필요한지**
4. **fragmentation 계산**: 헤더 20바이트, 마지막 조각 길이, offset ÷ 8 (시험에서 20~30%가 틀리는 부분!)
5. **reassembly는 destination에서만**
6. **2진수 ↔ dotted decimal 변환**과 **클래스 A, B, C 범위**
7. **subnet mask**가 뭐고 왜 필요한지

### 고민점

1. 모든 subnet이 같은 /24 mask를 쓰면, 컴퓨터가 없는 라우터 사이 링크도 주소 블록을 통째로 차지해요.
2. 이걸 어떻게 해결하는지는 다음 강의자료(Internet Protocol (2))에서 다룬다고 하셨어요.

### 2편에서 계속~

다음 편에서는 모든 subnet이 같은 크기의 mask를 쓰면서 생기는 주소 낭비를 어떻게 극복하는지 볼게용!

### 참고 자료

- 컴퓨터네트워크(CSE3212) 강의자료 Week 09. Internet Protocol (1)
- [RFC 791 — Internet Protocol](https://www.rfc-editor.org/rfc/rfc791)
- [RFC 950 — Internet Standard Subnetting Procedure](https://www.rfc-editor.org/rfc/rfc950)
- [RFC 4291 — IP Version 6 Addressing Architecture](https://www.rfc-editor.org/rfc/rfc4291)
- [RFC 6864 — Updated Specification of the IPv4 ID Field](https://www.rfc-editor.org/rfc/rfc6864)
