---
title : 컴퓨터 네트워크 [Internet Protocol][2편]
description: "CIDR와 주소 할당, route aggregation부터 라우터 내부, IP forwarding, NAT까지 정리해요."
---


# 컴퓨터네트워크 Internet Protocol (2): CIDR부터 Forwarding, NAT까지

## 들어가며

1편에서 네트워크 계층 개론부터 classful addressing, subnetting까지 봤죠?<br>
이번 편에서는 그 뒤를 이어서 **CIDR**랑 주소 할당, 라우터 내부, **IP forwarding**, **NAT**까지 쭉 정리해볼게요!

이번 주는 교수님 해외 출장 때문에 두 편 다 비대면 영상이었어요.<br>
강의자료는 **Week 10. Internet Protocol (2)** 하나고, 화요일 영상(12-01, 약 71분)에서 슬라이드 1~31, 목요일 영상(12-02, 약 85분)에서 32~62를 다뤘어요.<br>
두 개 합치면 2시간 반이 넘어요. 아따 길다!

이번 글의 흐름은 이래요.

1. **Part 1 — IP Addressing (2):** subnet addressing 다시 보기, VLSM, CIDR, 주소 할당 예제, route aggregation, special-purpose address
2. **Part 2 — What's Inside a Router:** control plane과 data plane, input port, queueing, longest prefix matching
3. **Part 3 — IP Forwarding:** direct·indirect delivery, forwarding 기법, 호스트와 라우터의 datagram 처리, 예제 4개
4. **Part 4 — Network Address Translation (NAT):** 사설 IP, 포트 번호로 주소 바꾸기, 장점과 논란
5. **Part 5 — IPv6 Tunneling [Optional]:** 시험엔 안 나오지만 개념만

라우터끼리 경로 정보를 주고받는 **IP routing**은 내용이 어려워서 13주차에 따로 한대요.

>그림은 강의자료를 그대로 쓰지 않고 한 장에 핵심 하나씩 새로 그렸고, 문제들은 클로드한테 내달라고 부탁한 거예요!

---

## Part 1. IP 주소 지정 (IP Addressing (2))

지난 시간에 classful addressing이랑 subnet addressing까지 봤으니까, 이번에는 그 뒤에 나온 **VLSM**과 **CIDR**를 볼 차례예요.<br>
흐름부터 한 장으로 잡고 갈게요.

![주소 배정 방식의 흐름](/assets/img/major/computer-network/2026-11-26-컴퓨터%20네트워크%20%20%5BInternet%20Protocol%5D%20%5B2편%5D/2-1.png)

교수님이 목요일 영상 시작할 때 강조하신 게 있어요.<br>
요즘은 **CIDR**가 거의 중심이고, classful addressing은 예전에 배운 사람들 머릿속에 남아 있대요.<br>
그 사이에 subnet addressing도 한동안 많이 쓰여서 용어가 시스템마다 섞여 있다고 하셨어요.

밖에서는 용어를 너무 strict하게 쓸 필요는 없지만, 수업에서는 classful → subnet → VLSM → CIDR를 **시간 순서대로 구분해서** 배웠다는 걸 기억해 달라고 하셨어요.

### 1-1. Subnet addressing 다시 보기

classful addressing은 network mask로 network address를 뽑아서 라우팅했죠.<br>
subnet addressing도 과정은 거의 같은데, network mask 대신 <mark class="pink">**subnet mask**</mark>를 써요.

![Subnet addressing: host ID 일부를 안에서만 network ID처럼](/assets/img/major/computer-network/2026-11-26-컴퓨터%20네트워크%20%20%5BInternet%20Protocol%5D%20%5B2편%5D/2-2.png)

왜 필요했냐면요!<br>
인터넷 주소는 꽤 **희소한 자원**이에요. 기관은 network ID를 발급받아서, 그 network ID로 시작하는 주소를 묶어서 쓸 권한을 가져요.<br>
예를 들어 클래스 B인 **128.32**를 받으면 뒤 두 자리(16비트)를 마음대로 써서 호스트 **약 6만 개**에 주소를 줄 수 있어요.

근데 이 기관 안에 독립적인 네트워크가 여러 개 있을 수 있잖아요.<br>
건물이 떨어져 있거나, 기술적인 이유로 서로 다른 데이터 링크 기술을 쓰면 라우터 입장에서는 **별도의 네트워크**로 봐야 해요.<br>
원칙대로면 각각 다른 network ID를 받아야 하는데, 이미 6만 개짜리를 돈 주고 사 온 상황이라 그게 어렵대요.

그래서 교수님 표현으로 잔머리를 굴린 게, <mark class="mint">host ID 일부를 내부에서만 network ID처럼 쓰는 것</mark>이에요.<br>
이 부분이 <mark class="pink">**subnet ID**</mark>고, network ID랑 subnet ID를 합친 **subnet address**를 라우팅할 때 network address 대신 조회해요.<br>
(교재는 'subnetid', 원래 RFC는 'subnet id'라고 써요.)

---

### 1-2. Variable-Length Subnet Mask (VLSM)

![VLSM: 기관 전체에 마스크 하나 → 랜카드마다 마스크 따로](/assets/img/major/computer-network/2026-11-26-컴퓨터%20네트워크%20%20%5BInternet%20Protocol%5D%20%5B2편%5D/2-3.png)

9주차 마지막에 본 예제를 떠올려 볼게요.<br>
세 네트워크에 24비트 subnet mask를 썼는데, 같은 기관이니까 **site-wide**, 그러니까 기관 안의 모든 라우터가 **같은 mask**를 쓰는 상황이었어요.

그러다 보니 라우터랑 라우터를 연결한 링크도 subnet 하나로 봐야 했어요.<br>
이 링크에는 랜카드가 딱 **두 개**뿐이에요. 250개 넘게 놓을 수 있는 subnet인데 point-to-point라서 IP 주소 두 개만 쓰는 거죠.<br>
너무 아깝잖아요...

그래서 나온 게 <mark class="pink">**VLSM**</mark>이에요.<br>
<mark class="mint">링크마다 subnet mask를 따로 설정할 수 있게 라우터 코드를 업데이트한 것</mark>이에요.<br>
강의자료 그림을 보면 같은 라우터인데 한쪽 랜카드는 **128.32.1.1/24**(subnet address 128.32.1.0), 다른 쪽은 **128.32.230.129/26**처럼 다르게 설정돼 있어요.

앞에서는 기관 전체가 같은 mask를 써서 **전역 변수**처럼 한 번 세팅하면 끝이었는데, VLSM에서는 **랜카드마다** 따로 설정해요.<br>
지난 수업에서 본 Windows 설정 화면도 랜카드별로 IP 주소랑 subnet mask를 넣게 돼 있잖아요? 그게 바로 VLSM을 고려해서 만든 UI라서 그렇대요. 신기하죠 👀

VLSM을 쓰면 sub-network마다 호스트 수를 다르게 줄 수 있어서 **더 세밀하게** 주소를 나눌 수 있어요.

---

### 1-3. Classless Inter-Domain Routing (CIDR)

링크마다 subnet mask를 주고 나면 약간 충격적인 사실이 보여요.<br>
<mark>더 이상 클래스가 필요 없어요.</mark>

VLSM의 원래 목적은 내부 네트워크를 쪼개는 거였어요. 밖으로 나가는 링크는 원래대로 클래스 기준이었을 거예요(128.32는 클래스 B니까 16비트).<br>
근데 다른 링크에 mask를 따로 적었으면, 바깥 링크에도 똑같이 적는 건 하나도 안 어렵잖아요?<br>
그럼 이 라우터는 클래스를 확인할 필요가 없어져요.

이걸 **전 세계 모든 라우터**에 적용하면 클래스 확인을 생략하고, subnet을 그냥 네트워크 주소로 보고, 인터넷 전체에 주소를 더 세밀하게 나눠 줄 수 있겠죠.<br>
이 아이디어에서 나온 게 <mark class="pink">**CIDR**</mark>(Classless Inter-Domain Routing)예요.

- 라우터가 더 이상 클래스에 의존하지 않아요.
- 대신 랜카드에 IP 주소를 적을 때 **mask를 반드시 같이 적기로** 모두가 약속해요.
- 클래스가 없으니 네트워크와 subnet을 구분할 방법도 없어져서, subnet mask라는 이름을 **CIDR mask**로 바꿨어요.

근데 CIDR mask는 전문가들이 쓰는 표준 용어고, 대부분 운영체제 UI는 여전히 **subnet mask**라고 써요. 다들 그렇게 배웠으니까요.<br>
그래서 subnet mask라고 생각해도 전혀 문제없대요.

라우터가 테이블에 CIDR mask까지 꼭 적어야 하는 오버헤드는 있지만, 네트워크마다 호스트 수를 유연하게 줄 수 있어서 널리 쓰이게 됐어요.<br>
지금 인터넷 주소 체계를 대표하는 게 바로 이거예요.

![CIDR: 주소만으로는 block을 알 수 없다](/assets/img/major/computer-network/2026-11-26-컴퓨터%20네트워크%20%20%5BInternet%20Protocol%5D%20%5B2편%5D/2-4.png)

> in classless addressing, an address cannot per se define the block the address belongs to

CIDR에서는 **IP 주소만 보고는 그 주소가 어느 네트워크에 속하는지 알 수 없어요.**<br>
그래서 IP 주소랑 CIDR mask를 링크마다 항상 같이 적어야 해요. mask는 255.255.255.0처럼 써도 되지만 길어서 보통 **/24**처럼 써요.

IP 주소랑 prefix length가 있으면 subnet address를 구할 수 있고, 그 안에서 쓸 수 있는 주소 범위를 <mark class="pink">**block**</mark>이라고 불러요.<br>
같은 230.8.24.56이라도 /n에 따라 block이 확 달라지는 거 보이시죠?<br>
/n이 1 커질 때마다 block 크기는 **절반**이 돼요.

---

### 1-4. 주소 할당 예제 1: 130.34.12.64/26을 같은 크기 4개로

이제 직접 나눠볼게요!<br>
어떤 기관이 **130.34.12.64/26**을 받았고, 안에 **호스트 수가 같은 subnet 4개**가 필요하대요. 내가 네트워크 관리자라면 어떻게 나눌까요?

![130.34.12.64/26을 같은 크기 4개로](/assets/img/major/computer-network/2026-11-26-컴퓨터%20네트워크%20%20%5BInternet%20Protocol%5D%20%5B2편%5D/2-5.png)

먼저 주소를 보면, 앞 세 옥텟이 24비트고 64는 2진수로 **01**000000이에요.<br>
26번째 비트까지만 쓰고 나머지는 다 0이죠. subnet addressing 식으로 보면 subnet 주소고, CIDR 식으로 보면 그냥 **네트워크 주소 하나**예요.

1. 상위 26비트가 고정이니까 남은 비트는 **6개**, 주소는 2⁶ = **64개**
2. 같은 크기 4개로 나누면 64 ÷ 4 = **16개**씩
3. 4개로 나누려면 2비트가 더 필요하니까 26 + 2 = **/28**
4. 27~28번째 비트를 00, 01, 10, 11로 바꾸면 네 subnet 완성!

| Subnet | Block | 범위 |
| --- | --- | --- |
| 1 | 130.34.12.64/28 | 64 ~ 79 |
| 2 | 130.34.12.80/28 | 80 ~ 95 |
| 3 | 130.34.12.96/28 | 96 ~ 111 |
| 4 | 130.34.12.112/28 | 112 ~ 127 |

80, 96, 112는 네 번째 옥텟 0101, 0110, 0111을 바꾼 값이에요.

>각 subnet의 시작 주소는 그 subnet의 주소 개수로 나누어떨어져요.
> <br>96 ÷ 16 = 6처럼요. 답을 다 쓰고 나서 이걸로 검산하면 실수를 잘 잡을 수 있어요ㅎㅎ
{:.tip}

---

### 1-5. 주소 할당 예제 2: 14.24.74.0/24를 120 · 60 · 10개로

조금 더 복잡한 버전이에요.<br>
14로 시작하니까 클래스 A 주소지만, prefix가 적혀 있으니 CIDR block이에요. 이걸 subnet 3개에 **120개, 60개, 10개**씩 줘야 해요.

![14.24.74.0/24를 120 · 60 · 10개로](/assets/img/major/computer-network/2026-11-26-컴퓨터%20네트워크%20%20%5BInternet%20Protocol%5D%20%5B2편%5D/2-6.png)

답은 여러 개일 수 있어요. /24니까 8비트, 즉 256개를 갖고 있는 거고요.<br>
120개를 앞에 둘 수도, 중간이나 뒤에 둘 수도 있지만 **앞에서부터 순서대로** 나누는 게 제일 깔끔해요.

#### ① 120개 → /25

120개를 담으려면 128개가 필요해요. prefix가 1 커지면 block이 절반이니까 256의 절반인 /25!<br>
**14.24.74.0/25** (0~127)

#### ② 60개 → /26

128개를 썼으니 14.24.74.128부터예요. 60개는 64개면 되니까 prefix를 하나 더 늘려요.<br>
**14.24.74.128/26** (128~191)

#### ③ 10개 → /28

128 + 64 = 192부터예요. 남은 걸 다 줘도 되지만 주소는 희소하니까 나중을 생각해서 **딱 맞게** 16개만! 64에서 16이면 절반의 절반이라 /28이에요.<br>
**14.24.74.192/28** (192~207)

다 합치면 208개라서 **208~255의 48개는 예비**로 남아요.

교수님이 개념 위주로 설명하셔서 처음엔 바로 안 와닿을 수 있대요.<br>
내가 관리자라고 생각하고 머릿속으로 한 번 풀어 보면 금방 이해된다고 하셨으니, <mark>이런 주소 나누기 문제는 꼭 연습해 두기!</mark>

이런건 문제로 풀어봐야 머리속에 박히겠죠?

{% include quiz-cidr-alloc.html %}

---

### 1-6. Route aggregation

주소 배정이랑 같이 알아야 하는 중요한 개념이 <mark class="pink">**route aggregation**</mark>이에요.<br>
<mark class="mint">인터넷 라우터들을 트리 모양으로 보고 주소를 그 구조에 맞춰 주면, 라우터마다 저장하는 테이블 크기를 확 줄일 수 있어요.</mark><br>
아래 라우터들의 경로를 **합쳐서 주소 하나로** 위 라우터에 알려 주는 방식이에요.

강의자료에 RFC 2008 문장이 인용돼 있는데, 지금 크기의 인터넷까지 라우팅을 키울 수 있었던 검증된 방법은 계층적 라우팅뿐이라는 내용이에요.

#### ① 무작위 배정 vs 계층적 배정

![주소를 계층적으로 주면 테이블이 작아진다](/assets/img/major/computer-network/2026-11-26-컴퓨터%20네트워크%20%20%5BInternet%20Protocol%5D%20%5B2편%5D/2-7.png)

- **왼쪽, 무작위 배정:** 위치랑 상관없이 주소를 줬어요. 라우터 19.12.4.8은 아래 주소들 사이에 규칙이 없으니까 하나하나 다 적어야 해요. **9개 엔트리**가 필요하고, 이걸 다른 라우터랑 공유하는 오버헤드도 엄청 커요.
- **오른쪽, 위치에 맞춘 배정:** 위쪽 라우터가 19.0.0.1이고 아래는 전부 19로 시작해요. 두 번째 자리로 19.1, 19.2를 나누고, 그 아래는 세 번째 자리로 또 나눠요. 그래서 19.0.0.1은 **19.1, 19.2, 나머지** 이렇게 **3개**면 끝!

9개가 3개로..! 엄청나네요.

#### ② 인천 비유

교수님이 든 비유가 진짜 직관적이었어요.<br>
아래쪽 전체를 인천이라고 하고, 한쪽은 미추홀구, 다른 쪽은 연수구, 그 안에 용현동 같은 동이 있다고 생각해 볼게요.<br>
그러면 밖에는 "인천 가는 건 이 라우터로 보내 주세요, 아래로는 제가 알아서 보낼게요"라고만 말하면 돼요.<br>
인천 라우터는 1번은 미추홀구, 2번은 연수구, 나머지는 3번. 이렇게만 알면 되는 거죠.

prefix 앞부분이 같은 것끼리 합쳐서 알리니까 주소를 **aggregation**했다고 해요.

#### ③ 주소 block 합치기 예시

![Route aggregation 예: 위로 올라갈수록 하나로 합쳐 알린다](/assets/img/major/computer-network/2026-11-26-컴퓨터%20네트워크%20%20%5BInternet%20Protocol%5D%20%5B2편%5D/2-8.png)

R2는 200.10.0.0, .32.0, .64.0, .96.0 이렇게 **/19** block 4개를 갖고 있어요. 크기가 같고 32씩 늘어나죠.<br>
이걸 합치면 **200.10.0.0/17** 하나로 R1에게 알리면 돼요. R1 테이블에는 딱 한 줄!<br>
R3도 똑같이 **200.10.128.0/17**을 알리고, R1은 이 둘을 또 합쳐서 바깥에 **200.10.0.0/16**으로 알려요.

<mark class="mint">위로 올라갈수록 엔트리가 합쳐져서 줄어드는 것</mark>, 이게 route aggregation이고, sub-network의 반대라는 뜻으로 <mark class="pink">**supernetting**</mark>이라고도 해요.

>슬라이드 15는 같은 시나리오에서 실제 라우터 테이블이 압축되는 걸 보여 줘요.
> <br>next-hop이나 default router가 나와서 Part 3을 보고 나서 보면 바로 이해돼요. 교수님이 설명은 생략했지만 **시험에는 나올 수 있대요!**
{:.warn}

---

### 1-7. 특수 목적 주소 (IPv4 Special-Purpose Addresses)

주소 중에는 **특수 목적**으로 쓰여서 일반 주소로 안 주는 범위가 있어요.<br>
강의자료 표는 교재 1판에서 가져와서 조금 오래됐대요. 다 외울 필요는 없고 상식으로 알아 두면 돼요.

#### ① host ID가 전부 0 / 전부 1

![host ID가 전부 0이거나 전부 1이면 특별한 주소](/assets/img/major/computer-network/2026-11-26-컴퓨터%20네트워크%20%20%5BInternet%20Protocol%5D%20%5B2편%5D/2-9.png)

지금까지 host ID 값이 있으면 그게 호스트 하나에 붙는다고 설명했는데, 사실 정확히는 조금 틀린 설명이었대요. 여기서 보정하고 갈게요.

표에서 host ID가 **−1**이면 특정 목적의 주소라는 뜻이에요.<br>
"−1이 어떻게 나와요?" 싶은데, C 언어에서 32비트 int에 −1을 넣고 unsigned int로 바꿔 보면 2의 보수 때문에 **모든 비트가 1**이에요.<br>
host ID 길이가 매번 달라서 그냥 −1로 퉁쳐서 써 둔 거래요. 오 이렇게 표기하는구나 했어요ㅎㅎ

- <mark class="pink">**host ID가 모두 1:**</mark> 그 네트워크 전체에 **broadcast**
- <mark class="pink">**host ID가 모두 0:**</mark> 그 **네트워크 자체**를 가리킴

<mark>그래서 host ID가 n비트면 실제로 줄 수 있는 주소는 2ⁿ − 2개예요.</mark>

#### ② Loopback (127.x.y.z)

![Loopback (127.x.y.z): 내 컴퓨터 안에서만 돈다](/assets/img/major/computer-network/2026-11-26-컴퓨터%20네트워크%20%20%5BInternet%20Protocol%5D%20%5B2편%5D/2-10.png)

network ID가 **127**이면 <mark class="pink">**loopback**</mark> 주소예요.<br>
전기전자 쪽에서 출력 단자에서 입력 단자로 케이블을 꽂아서, 장비가 자기가 낸 신호를 받을 수 있는지 테스트하는 걸 loopback이라고 한대요.

**내 컴퓨터 안의 다른 프로세스**한테 데이터를 보내고 싶을 때 써요. 대표가 **127.0.0.1**이죠.<br>
destination을 127.x로 적어 보내면 네트워크 계층이 바로 다른 쪽으로 넘겨줘요.<br>
<mark class="mint">데이터 링크나 physical 계층으로는 안 내려가서 밖에서는 이 packet이 안 보여요.</mark><br>
Unix 계열은 보통 이걸 디바이스 드라이버(loopback interface)로 구현한대요(슬라이드 21). 모든 운영체제가 그런 건 아니고요.

#### ③ 0.0.0.0 (all-zero address)

![0.0.0.0: 아직 IP가 없을 때 '나'를 대신하는 주소](/assets/img/major/computer-network/2026-11-26-컴퓨터%20네트워크%20%20%5BInternet%20Protocol%5D%20%5B2편%5D/2-11.png)

0.0.0.0은 **자기 자신**을 가리킬 때도 써요.<br>
아직 IP를 못 받았을 때 자기 대신 0.0.0.0을 적는 거예요. 예를 들어 IP가 없는 기기가 DHCP 서버한테 물어볼 때 source를 0.0.0.0, destination을 255.255.255.255로 보내요.<br>
DHCP는 나중에 다시 나온대요!

#### ④ Limited broadcast와 directed broadcast

![Limited broadcast vs Directed broadcast](/assets/img/major/computer-network/2026-11-26-컴퓨터%20네트워크%20%20%5BInternet%20Protocol%5D%20%5B2편%5D/2-12.png)

- <mark class="pink">**Limited broadcast (255.255.255.255):**</mark> packet을 만든 컴퓨터와 **같은 네트워크**에 있는 호스트들만 받아요. 다음 홉으로 보낼 수 있는 라우터는 이 packet을 **버려요.**
- <mark class="pink">**Directed broadcast:**</mark> network ID를 적고 뒤를 전부 1로 채운 주소예요(예: 221.45.71.255). 그 네트워크로 forwarding해서 **안에 있는 모든 기기**에 뿌리라는 뜻이에요.

>둘 다 broadcast지만 출발점이 달라요.
> <br>limited는 **내 네트워크 안에서** 만들어져서 밖으로 못 나가고, directed는 보통 **바깥에서** 만들어져서 라우터에 도착한 다음에 그 네트워크에 뿌려져요.
{:.warn}

---

## Part 2. 라우터 내부 (What's Inside a Router)

화요일 영상은 라우터 내부 구조까지 다뤘어요.<br>
라우터가 안에서 어떻게 생겼는지 한번 열어볼게요!

### 2-1. Control plane과 data plane

![라우터 내부: 두 개의 평면](/assets/img/major/computer-network/2026-11-26-컴퓨터%20네트워크%20%20%5BInternet%20Protocol%5D%20%5B2편%5D/2-13.png)

인터넷 프로토콜은 크게 두 평면으로 나눠서 볼 수 있다고 했죠.

- <mark class="pink">**Control plane**</mark>(제어 평면): 라우터끼리 어디가 교통 상황이 좋은지 정보를 주고받고, 그걸로 라우터 동작을 제어해요. 꽤 느려서 **밀리초(ms)** 단위예요.
- <mark class="pink">**Data plane**</mark>(데이터 평면): 들어온 packet을 출력 포트로 내보내요. 교차로에서 신호등이 차를 보내 주는 쪽이에요. 여기가 빠를수록 인터넷이 원활해지니까 **나노초(ns)** 단위로 돌아가요.

컴퓨터 구조로 보면 이렇게 생겼어요.

- **Routing processor:** 일종의 **CPU**예요. 절차적인 코드가 돌면서 라우터 정보를 주고받고 업데이트해요. 진짜 라우터 장비는 인텔 CPU를 거의 안 쓰고, 저가형 공유기는 **ARM CPU**를 쓰는 경우도 많대요.
- **High-speed switching fabric:** <mark class="mint">입력 포트로 들어온 packet의 차선을 바꿔서 출력 포트로 보내는 연결이 직물(fabric) 같아서</mark> 이렇게 불러요. 보통 **ASIC**(주문형 반도체)으로 만들고, 이게 싸게 풀려서 공유기 정도는 쉽게 만들 수 있게 됐대요.
- **Input / output ports:** packet이 오면 헤더를 보고 어느 output port로 보낼지 판단해요. 대형 라우터는 이 부분이 랜카드처럼 따로 돼 있는 경우가 많대요.

비유하면 교차로(roundabout)가 있고, 관제 센터(station manager), 들어오는 톨게이트(entry stations), 나가는 길(exit roads)이 있는 모습이에요.

---

### 2-2. Input port에서 일어나는 일

![Input port에서 일어나는 일](/assets/img/major/computer-network/2026-11-26-컴퓨터%20네트워크%20%20%5BInternet%20Protocol%5D%20%5B2편%5D/2-14.png)

switching fabric 앞부분을 확대해 볼게요.

- **Line termination:** 케이블이 꽂힌 끝부분이에요. 들어온 신호를 **비트**로 바꿔요(physical layer).
- **Link layer protocol:** 이더넷 같은 링크 계층 프로토콜에 따라 **프레임**에서 정보를 뽑아내요.
- **Lookup, forwarding:** 라우터니까 **IP 헤더**를 보고, input port 메모리에 있는 forwarding table에서 나갈 포트를 찾아요("match plus action"). 그리고 switching fabric으로 넘기는 게 **forwarding**이에요.
- **Queueing:** 교차로에 차가 밀리듯 packet이 쌓이면 바로 못 들어가고 기다려요. 이게 <mark class="pink">**input port queueing**</mark>이에요.

---

### 2-3. Queueing delay는 어디서 생길까

![Queueing delay는 주로 output port에서 생긴다](/assets/img/major/computer-network/2026-11-26-컴퓨터%20네트워크%20%20%5BInternet%20Protocol%5D%20%5B2편%5D/2-15.png)

고급 라우터는 input queueing을 줄이는 기법이 많고 대부분 빨라서, queueing delay에서 input queue 영향은 비교적 작대요.

여기서 슬라이드에 없는 얘기를 교수님이 덧붙이셨어요.<br>
<mark>queueing delay의 제일 큰 원인은 output port의 queue예요.</mark><br>
나가는 링크 rate가 들어오는 속도보다 훨씬 느린 경우가 많아서 뒤쪽에서 많이 기다린대요.<br>
(교수님이 그림을 못 넣으셨다고 직접 아쉬워하셨어요ㅎㅎ 그래서 제가 그려봤어요!)

---

### 2-4. Destination-based forwarding과 generalized forwarding

- **Destination-based forwarding:** 예전 방식이에요. **도착지 IP 주소만** 보고 output port를 정해요.
- **Generalized forwarding:** 더 일반화해서, **SDN**처럼 헤더의 아무 필드나 보고 forwarding 규칙을 만들 수 있어요.

이건 참고만 하고 넘어가도 된대요.

---

### 2-5. 범위로 적은 forwarding table의 문제

이제 forwarding table을 더 짧게 적는 방법을 볼게요.

![범위로 적으면 길어지는 테이블, prefix로 적으면 4줄](/assets/img/major/computer-network/2026-11-26-컴퓨터%20네트워크%20%20%5BInternet%20Protocol%5D%20%5B2편%5D/2-16.png)

강의자료 테이블은 주소 범위로 적혀 있어요. 앞 16비트(11001000 00010111)는 다 같고 세 번째 바이트만 달라요.

- 첫 번째(00010000~00010111)랑 두 번째(00011000)는 **네트워크 주소 하나**로 딱 적을 수 있어요.
- 세 번째(00011001~00011111)는 **한 줄로 못 적어요.** 네트워크 주소는 뒤가 000부터 111까지 전부라고 약속했으니까 001, 010, 011, 100, 101, 110, 111을 다 나열해야 하거든요.

근데 딱 보면 "00011000"이랑 "그 나머지 `00011***`" 두 줄로 쓰면 훨씬 간단할 것 같지 않나요?<br>
<mark class="mint">범위가 깔끔하게 안 나뉘면 어떻게 할까?</mark> 그걸 해결해 주는 게 바로 다음 규칙이에요.

---

### 2-6. Longest prefix matching

인터넷 만든 사람들이 고민해서 내놓은 답이 <mark class="pink">**longest prefix matching**</mark>이에요.<br>
<mark class="mint">주소 앞부분(prefix) 중에 destination이랑 가장 길게 맞는 걸 우선한다는 규칙</mark>이에요.

> when looking for forwarding table entry for given destination address, use longest address prefix that matches destination address

#### ① 인천 주소 비유

![Longest prefix matching을 택배 주소로](/assets/img/major/computer-network/2026-11-26-컴퓨터%20네트워크%20%20%5BInternet%20Protocol%5D%20%5B2편%5D/2-17.png)

교수님이 슬라이드만으로는 이해하기 어려울 것 같다면서, 올해 처음으로 **인천 주소 비유**를 들어 주셨어요. 앞 16비트는 다 같으니 "인천"이라고 할게요.

| prefix | 비유 | IF |
| --- | --- | --- |
| `00010***` | 인천 서구 | 0 |
| 00011000 | 인천 미추홀구 용현동 | 1 |
| `00011***` | 인천 미추홀구 | 2 |
| otherwise | 그 밖 | 3 |

택배 주소랑 비교해서 **가장 길게 맞는 규칙**을 따른다고 생각하면 돼요.

- **인천 서구 가정동:** 서구만 맞으니까 **0번**
- **인천 미추홀구 숭의동:** 미추홀구까지 맞고 용현동은 아니니까 **2번**
- **인천 미추홀구 용현동:** 미추홀구랑 용현동 둘 다 맞지만, 용현동까지 맞는 게 더 기니까 **1번**

미추홀구 주소 중에 용현동만 아니면 전부 2번으로 가요.<br>
<mark>구체적으로 적은 규칙은 예외처럼 먼저, 나머지는 짧게 맞는 것 중 제일 긴 걸로!</mark><br>
그래서 범위로는 여러 줄이던 테이블을 **몇 줄**로 깔끔하게 적을 수 있어요. 비유로 들으니까 확 와닿았어요 🥹

#### ② 강의자료 예시

세 번째 바이트가 **00010110**이면 `00010***`만 맞으니 **0번**이에요.<br>
**00011000**이면 1번·2번 둘 다 맞지만 더 긴 1번 규칙으로 **1번**이에요.

>교수님이 목요일 복습에서 또 강조하셨어요.
> <br>input port에 line termination이나 queue가 있는 것도 중요하지만, 그보다 **forwarding할 때 longest prefix matching을 쓴다**는 걸 꼭 기억하래요. Part 3에서 직접 손으로 풀어볼게요!
{:.note}

---

## Part 3. IP 포워딩 (IP Forwarding)

여기부터는 목요일 영상(12-02) 내용이에요.<br>
addressing이랑 붙어서 계속 나올 수밖에 없는 게 **forwarding**이에요. forwarding에서 하는 일을 좀 더 자세히 보고, 실제 forwarding table까지 만들어 볼게요.

### 3-1. 호스트에서의 forwarding: direct와 indirect

호스트가 packet을 보낼 때는 크게 두 가지로 나눠요.

#### ① Direct delivery

![Direct delivery: 같은 네트워크면 라우터가 필요 없다](/assets/img/major/computer-network/2026-11-26-컴퓨터%20네트워크%20%20%5BInternet%20Protocol%5D%20%5B2편%5D/2-18.png)

<mark class="mint">destination이 같은 네트워크에 있으면 라우터를 거칠 필요가 없어요.</mark> 이걸 <mark class="pink">**direct delivery**</mark>라고 해요.<br>
A가 스위치에 packet을 넘기면 스위치가 broadcast를 하거나, address learning으로 알고 있으면 바로 unicast해서 전달해요.<br>
이때 IP는 **packet 만드는 것 말고는 하는 일이 거의 없어요.** 라우터도 안 끼고요.

#### ② Indirect delivery

![Indirect delivery: 가장 가까운 라우터에 맡긴다](/assets/img/major/computer-network/2026-11-26-컴퓨터%20네트워크%20%20%5BInternet%20Protocol%5D%20%5B2편%5D/2-19.png)

A가 여러 홉을 거쳐야만 B에게 갈 수 있으면, A는 뒤쪽 네트워크가 어떻게 생겼는지 몰라요.<br>
그래서 반드시 거쳐야 하는 **제일 가까운 라우터**를 골라서 거기에 맡겨요. 이게 <mark class="pink">**indirect delivery**</mark>예요.

근데 "스위치를 거쳤는데 왜 직접 배송이에요?" 싶을 수 있잖아요?<br>
여기서는 **IP 계층 관점**으로 봐요. 스위치는 2계층 장비라서 3계층 입장에서는 안 보이고, 그냥 길이 있는 것처럼 보여요. 그래서 direct예요. 3계층 장비인 라우터가 끼면 indirect고요.

---

### 3-2. Next-hop router, gateway, default router

![Default router: 모르는 곳은 전부 기본 라우터로](/assets/img/major/computer-network/2026-11-26-컴퓨터%20네트워크%20%20%5BInternet%20Protocol%5D%20%5B2편%5D/2-20.png)

indirect delivery를 하려면 목적지마다 **전달해 줄 다음 라우터**를 알아야 해요.<br>
B나 C는 R1을 거치고, 다른 쪽 D는 R2로 보내야 하는 식이에요.

- <mark class="pink">**Next-hop router:**</mark> 이 다음 라우터를 부르는 이름이에요.
- <mark class="pink">**Gateway:**</mark> 좀 덜 이론적인 표현이에요. 내 기관의 **관문**으로 밖에 내보낸다는 비유예요.
- <mark class="pink">**Default router:**</mark> 아는 호스트 몇 개는 표로 외울 수 있어도 전 세계 호스트를 다 적을 순 없잖아요. 그래서 **모르는 나머지는 기본 라우터 하나로** 보내요.

앞에서 본 테이블에 default가 적혀 있던 이유가 이거였어요!

---

### 3-3. Forwarding 기법

direct·indirect, gateway, default router 같은 개념은 처음부터 정해진 게 아니라 연구자들이 나중에 이론으로 정리한 거래요.<br>
그래서 교재(Forouzan)는 **테이블을 줄이기 위한 forwarding 기법**을 하나씩 나눠서 설명해요. 테이블에 뭘 적느냐의 관점에서 다시 볼게요.

#### ① Route method vs next-hop method

![Route method vs Next-hop method](/assets/img/major/computer-network/2026-11-26-컴퓨터%20네트워크%20%20%5BInternet%20Protocol%5D%20%5B2편%5D/2-21.png)

- <mark class="pink">**Route method:**</mark> source routing처럼 B로 가는 **전체 경로**(R1 → R2 → B)를 적고 "이대로 가!" 해요. 목적지에서 멀수록 **테이블이 엄청 커져요.**
- <mark class="pink">**Next-hop method:**</mark> **바로 다음 홉**만 적어요. 적는 양이 확 줄어요.

next-hop은 정보가 적다 보니, R1에 갔는데 R1 표가 R2에서 R3로 바뀌어 있으면 R3 쪽으로 갈 수도 있어요.<br>
route method는 정해진 길로 가는 **강제성**이 있고, next-hop은 **라우터마다 알아서 판단**해요.<br>
유연하긴 한데, packet이 여러 길로 퍼져서 **도착 순서가 뒤바뀌는** 원인이 되기도 해요.

#### ② Network-specific method

![Host-specific vs Network-specific](/assets/img/major/computer-network/2026-11-26-컴퓨터%20네트워크%20%20%5BInternet%20Protocol%5D%20%5B2편%5D/2-22.png)

목적지를 호스트 하나하나로 적으면 테이블이 너무 커져요.<br>
그래서 <mark class="mint">같은 네트워크 기기들은 퉁 쳐서 네트워크 주소 하나로 적는</mark> <mark class="pink">**network-specific method**</mark>를 써요. "인천 갈 때는 이 라우터가 next hop!" 이런 식이에요.

보통은 이렇게 **네트워크 주소로 적는 게 일반적**이에요.<br>
그리고 이 방식은 **longest prefix matching이랑 궁합이 좋아요.** 호스트로만 적으면 longest prefix matching이 필요 없거든요.

#### ③ Host-specific method

목적지에 **호스트 주소를 직접** 적는 방식이에요.<br>
효율은 떨어지지만 관리자가 특정 호스트 경로를 세밀하게 정하고 싶을 때 써요. 사실상 network-specific이랑 **섞어 쓰는 경우**라고 보면 돼요.

#### ④ Default method

적혀 있지 않은 나머지를 처리할 **기본 라우터**를 두는 방식이에요. 그러면 인터넷 어딘가에서 누가 전달해 주겠지~ 하고 넘길 수 있어요.

![Default = 0.0.0.0/0 엔트리](/assets/img/major/computer-network/2026-11-26-컴퓨터%20네트워크%20%20%5BInternet%20Protocol%5D%20%5B2편%5D/2-23.png)

<mark>longest prefix matching으로 보면, default는 0.0.0.0/0 엔트리 하나랑 같아요.</mark>

| Destination | Next hop |
| --- | --- |
| 10.0.0.0/8 | R1 |
| 192.168.0.0/16 | R2 |
| 0.0.0.0/0 (default) | R3 |

(강의에서는 prefix 길이를 따로 말씀 안 하셔서 /8, /16은 제가 예시로 붙였어요.)<br>
192.168.0.1은 192.168.0.0이 더 정확히 맞으니 R2로 가요. 아무 데도 안 맞는 주소는 /0인 default만 남아서 default로 가고요.

>- **Route method:** 전체 경로를 적음, 강제성 있음, 테이블이 커짐
>- **Next-hop method:** 다음 홉만 적음, 테이블 작음, 라우터마다 판단
>- **Network-specific:** 네트워크 주소로 적음, 가장 일반적, LPM과 짝
>- **Host-specific:** 호스트 주소로 적음, 비효율적이지만 세밀하게 통제
>- **Default:** 0.0.0.0/0 하나로 나머지 전부를 기본 라우터로
{:.note}

---

### 3-4. 호스트가 datagram을 받으면

![호스트가 datagram을 받으면](/assets/img/major/computer-network/2026-11-26-컴퓨터%20네트워크%20%20%5BInternet%20Protocol%5D%20%5B2편%5D/2-24.png)

호스트가 IP datagram을 받으면 어떻게 처리하는지 볼게요.<br>
datagram은 **밖(데이터 링크)에서 올라올 수도** 있고, TCP나 UDP를 거쳐 **프로그램에서 내려올 수도** 있어요.

호스트에는 **routing table(forwarding table)** 이 있고, datagram을 받을 때마다 이걸 확인해요.<br>
참고로 Unix에서 (kernel IP) routing table이라고 부르는 걸 요즘 교재는 forwarding table, RFC는 FIB(forwarding information base)라고 불러요.

1. **내가 받아야 하는 거면 → protocol 필드 보고 위로!** destination이 내 IP 중 하나거나 multicast·broadcast라서 내가 받아야 할 때예요. 다시 아래로는 안 내려가요.
2. **아니면 → forwarding function으로.** 밖 어딘가로 가야 해요. direct면 데이터 링크로 넘기기만 하면 되고, 아니면 indirect예요.
3. **버려야 하는 경우.** TTL이 0이 되는 경우처럼 버려야 할 때가 있어요. forwarding이 허용 안 된 호스트도 조용히 버려요. 이때 source한테 왜 버렸는지 알려 주는 **ICMP 메시지**를 보낼 수 있어요. ICMP는 다음 글에서 자세히!

---

### 3-5. 라우터가 datagram을 받으면

라우터의 forwarding function도 앞이랑 거의 겹쳐요.

#### ① Forwarding table의 네 칸

| 칸 | 내용 |
| --- | --- |
| **Destination** | 보통 네트워크 주소 |
| **Mask** | destination이랑 합쳐서 네트워크 주소를 나타냄 |
| **Next hop** | 다음 라우터 주소 (직접 연결이면 비움) |
| **Interface** | next hop으로 가기 위해 쓰는 랜카드 |

슬라이드 테이블들은 이해하기 쉽게 이 중 일부만 적어 둔 거라는 점 주의!

#### ② 핵심 규칙과 그 밖의 특징

- forwarding의 핵심 알고리즘은 **longest prefix matching**이에요.
- 설정 때문에 **같은 길이로 여러 엔트리가 동시에 맞으면**, 대부분은 **먼저 찾은 것(first entry)** 을 써요. 그중 하나를 골라 **load balancing**하는 구현도 있대요.
- IP forwarding은 <mark class="pink">**hop-by-hop**</mark>이에요. 라우터 하나가 전체 경로를 다 알지는 않아요.
- forwarding table은 다른 라우터랑 정보를 주고받으며 업데이트돼요. 이때 쓰는 게 <mark class="pink">**routing protocol**</mark>이고 RIP, OSPF, BGP, IS-IS가 유명해요. 수업에서 비중은 작지만 통신사나 네트워크 엔지니어가 목표면 공부해야 한대요.

>**집에 있는 공유기는요?**
> <br>유무선 공유기나 L3 스위치는 **routing protocol을 보통 지원 안 해요.** 100만 원짜리라도 대부분 그렇대요! 홈 네트워크는 통신사가 집까지 알아서 보내 준다고 가정하고 만들어서, 다른 라우터랑 얘기할 이유가 없대요.
{:.tip}

#### ③ Routing table vs forwarding table

요즘 네트워크 분야는 forwarding과 routing을 구분하는데, 예전 시스템이나 교재는 크게 구분을 안 했대요.<br>
대표적인 게 우리가 배우는 Forouzan의 『TCP/IP Protocol Suite』예요. 여기 나오는 routing table은 **요즘 의미로 거의 다 forwarding table**이에요.

그래서 수업에서는 둘을 굳이 구분하지 않고, **시험에서도 구분하라고 안 한대요.** 다만 현업에서는 구분해서 쓴다는 것만 알아 두기!

---

### 3-6. 예제 1: 그림만 보고 R1의 forwarding table 만들기

![그림만 보고 R1의 forwarding table 만들기](/assets/img/major/computer-network/2026-11-26-컴퓨터%20네트워크%20%20%5BInternet%20Protocol%5D%20%5B2편%5D/2-25.png)

교수님이 <mark>시험에 자주 낸다</mark>고 하신 유형이에요. 그림만 보고 R1 테이블을 만들어 볼게요!

1. **칸 정하기.** Destination, Mask, Next hop, Interface 네 칸이 있어야 완전한 테이블이에요.
2. **R1에 직접 붙은 네트워크 채우기.** 그림에 네트워크 주소랑 prefix length가 있으니 4개를 destination으로 적어요. mask는 원래 255.255.255.128처럼 써야 하지만 /25처럼 써도 돼요.
3. **Next hop은 비우고 interface만.** 직접 붙은 네트워크는 direct라서 next hop이 없어요. 대신 나갈 랜카드는 적어요. 180.70.65.128/25는 m0, 201.4.16.0/22는 m1, 201.4.22.0/24는 m3, 180.70.65.192/26은 m2예요.
4. **외부 인터넷은 default로.** 0.0.0.0으로 적기도 하지만 "default, default"로 적어도 괜찮대요.
5. **Default의 next hop.** 이건 indirect예요. 아래쪽 라우터 옆에 적힌 **180.70.65.200**을 그 라우터 랜카드 주소로 보면 돼요. 가는 인터페이스는 **m2**예요.

| Destination | Mask | Next hop | Interface |
| --- | --- | --- | --- |
| 180.70.65.192 | /26 | – | m2 |
| 180.70.65.128 | /25 | – | m0 |
| 201.4.22.0 | /24 | – | m3 |
| 201.4.16.0 | /22 | – | m1 |
| default | default | 180.70.65.200 | m2 |

완성! 엔트리 순서는 상관없고, 강의자료는 mask가 긴 순서로 정렬돼 있어요.

여기서 4번 default 줄을 제일 많이 빠뜨린대요. 직접 붙은 네트워크만 적고 끝내면 안 돼요!

---

### 3-7. 예제 2·3: longest prefix matching 손으로 풀기

packet이 R1에 왔을 때 어떻게 forwarding하는지 설명하는 문제예요.<br>
엔트리마다 **네트워크 주소랑 mask로 맞는지** 확인하고, 여러 개 맞으면 **prefix가 제일 긴 것**으로 보내요.

교수님 풀이법은 이거예요. 제일 효율적이거나 실제 라우터 구현은 아니지만 손으로 풀기엔 딱이에요.<br>
<mark class="mint">맨 위 엔트리부터 하나씩 맞는지 보고, 몇 비트 맞았는지 옆에 적어 두고, 다 적은 다음 제일 긴 걸 고르기!</mark>

#### ① 목적지 180.70.65.140

![180.70.65.140: 네 번째 옥텟 비교](/assets/img/major/computer-network/2026-11-26-컴퓨터%20네트워크%20%20%5BInternet%20Protocol%5D%20%5B2편%5D/2-26.png)

- **180.70.65.192/26:** 앞 세 옥텟은 맞아요. /26이니까 네 번째 옥텟 **앞 2비트**를 봐요. 192 = 128 + 64 = **11**000000이고(클래스 C 시작이 192라 외워 두면 좋대요), 140은 **10**001100이에요. 11 ≠ 10이라 **불일치**
- **180.70.65.128/25:** 앞 1비트만 봐요. 128 = **1**0000000, 140 = **1**0001100. **일치, 25비트!**
- **201.x 두 개:** 첫 옥텟부터 달라서 불일치
- **default:** 0비트 매칭으로 봐요

25비트랑 0비트 중에 더 긴 25비트, 그래서 **m0**로 보내요. 성공!

>**140을 2진수로 빨리 바꾸는 법**
> <br>2로 계속 나눠도 되지만 큰 수부터 들어가는지 보는 게 빨라요. 140은 128이 들어가니까 첫 비트 1, 남은 건 12. 12에는 64, 32, 16이 안 들어가니 0, 0, 0. 12 = 8 + 4라서 1100. 그래서 **10001100**!
{:.tip}

강의자료 풀이는 mask가 긴 순서라 두 번째에서 멈추는데요,<br>
교수님은 <mark>뒤에 더 긴 게 맞을 수도 있으니 나머지 엔트리도 꼭 확인하라</mark>고 강조하셨어요.

#### ② 목적지 201.4.22.35

![201.4.22.35: 세 번째 옥텟 비교](/assets/img/major/computer-network/2026-11-26-컴퓨터%20네트워크%20%20%5BInternet%20Protocol%5D%20%5B2편%5D/2-27.png)

- **180.70.x 두 개:** 딱 봐도 불일치
- **201.4.22.0/24:** 세 옥텟만 맞으면 돼요. **일치, 24비트!**
- **201.4.16.0/22:** 201.4는 맞았어요. 앞 두 옥텟이 16비트니까 세 번째 옥텟 **앞 6비트**를 봐요. 22 = 16 + 4 + 2 = **000101**10, 16 = **000100**00. 6비트가 달라서 **불일치**
- **default:** 0비트

제일 긴 건 24비트라서 **m3**로 보내요. 이것도 완료!

다른 주소로도 손에 익혀볼까요? 이런건 문제로 풀어봐야 머리속에 박히겠죠?

{% include quiz-lpm.html %}

---

### 3-8. 예제 4: forwarding table만 보고 토폴로지 그리기

![테이블만 보고 토폴로지 그리기](/assets/img/major/computer-network/2026-11-26-컴퓨터%20네트워크%20%20%5BInternet%20Protocol%5D%20%5B2편%5D/2-28.png)

이번엔 반대로 R1 테이블(교재 Table 6.2)만 보고 그림을 그려 볼게요.

| Mask | Network | Next hop | Interface |
| --- | --- | --- | --- |
| /26 | 140.6.12.64 | 180.14.2.5 | m2 |
| /24 | 130.4.8.0 | 190.17.6.2 | m1 |
| /16 | 110.70.0.0 | – | m0 |
| /16 | 180.14.0.0 | – | m2 |
| /16 | 190.17.0.0 | – | m1 |
| default | default | 110.70.4.6 | m0 |

1. **R1이랑 인터페이스부터.** m0, m1, m2가 있으니까 R1에서 선을 세 개 빼요.
2. **Next hop 있는 엔트리 → indirect.** 140.6.12.64/26은 m2 쪽이고 next hop이 180.14.2.5예요. m2 쪽에 **180.14.2.5 라우터**가 있고 그 뒤에 140.6.12.64/26이 있는 거죠. 130.4.8.0/24도 똑같이 m1 쪽 **190.17.6.2** 라우터 뒤에 있어요.
3. **Next hop 없는 엔트리 → R1에 직접 붙은 네트워크.** 110.70.0.0/16은 m0, 190.17.0.0/16은 m1, 180.14.0.0/16은 m2예요. 그리고 next-hop 라우터 주소 190.17.6.2와 180.14.2.5가 각각 190.17.0.0/16, 180.14.0.0/16 안에 들어 있죠? 그 라우터들이 R1이랑 같은 네트워크에 붙어 있다는 뜻이에요.
4. **Default → 나머지 인터넷.** m0 쪽에 랜카드가 **110.70.4.6**인 라우터가 있고, R1은 이 default router로 나머지 인터넷에 가요.

>**실수하기 쉬운 부분!**
> <br>next-hop 라우터랑 130.4.8.0 네트워크가 **바로 붙어 있다고 착각하면 안 돼요.** R1이 가진 정보로는 그 사이를 몰라요. 바로 붙어 있을 수도, 아닐 수도 있어요. 그래서 **구름(Unknown)으로 그리는 게 정답**이에요.
{:.warn}

이런 테이블을 보고 그림을 그릴 수 있게 **꼭 연습**해 두래요. 시험에 충분히 나올 수 있고, 그리면서 forwarding 개념을 얼마나 이해했는지도 확인할 수 있어요.

---

### 3-9. Multi-homed host [Optional]

>시험에 안 나와요!
{:.warn}

스마트폰은 Wi-Fi랑 LTE·5G를 같이 쓰잖아요. 둘은 서로 다른 데이터 링크 기술이에요.<br>
컴퓨터 하나가 두 네트워크에 동시에 붙으면 지금까지 얘기가 훨씬 복잡해지는데, 이런 호스트를 <mark class="pink">**multi-homed host**</mark>라고 해요.<br>
학부에서는 보통 안 다뤄서, 관심 있는 사람만 슬라이드 45~47을 보면 돼요.<br>
(RFC 1122의 strong/weak host model이 나오는데, 기본값이 Linux는 weak, 최신 Windows는 strong이래요.)

---

## Part 4. 주소 변환 (Network Address Translation, NAT)

<mark class="pink">**NAT**</mark>는 거의 모든 공유기에 들어 있고, 인터넷 역사에서 꽤 중요한 기술이에요.<br>
네트워크 **면접 질문**으로도 충분히 나올 수 있대요. 꼭 기억해 두기!

### 4-1. NAT가 해결하려는 상황

집에 공유기를 달면 밖으로 나가는 회선은 한 달에 4~5만 원씩 내고 빌려 쓰는 거예요.<br>
통신사는 이때 쓸 수 있는 **IP 개수를 제한**해요. 예전엔 딱 하나만 주는 경우가 많았고, 요즘은 IoT 때문에 4~5개까지 주기도 하지만 여전히 적어요.<br>
그런데 집 안 기기는 계속 늘어나죠. 그래서 공유기가 각 기기에 IP를 나눠 줘요.

근데 문제가 있어요!<br>
인터넷은 **네트워크 주소로 위치를 판단해서** forwarding해요. 그래서 주소가 겹치면 안 되고, 대부분 **유니크한 IP**를 가정하고 만들어졌어요.

---

### 4-2. 사설 IP 주소 (Private IP Address)

![사설 IP는 여러 곳에서 똑같이 쓰인다](/assets/img/major/computer-network/2026-11-26-컴퓨터%20네트워크%20%20%5BInternet%20Protocol%5D%20%5B2편%5D/2-29.png)

예외가 있어요. **10/8, 172.16/12, 192.168/16** 같은 주소는 <mark class="pink">**사설 네트워크**</mark>(private network)용이라 여러 곳에서 **재사용**해도 돼요.<br>
대신 이 주소로는 밖이랑 직접 통신을 못 해요. 같은 주소를 쓰는 곳이 전 세계에 엄청 많으니까 찾아갈 수가 없죠.

<mark class="mint">공인 IP 하나랑 사설 주소들로 밖이랑 통신하게 해 주는 것</mark>이 NAT예요.<br>
<mark>목표는 로컬 네트워크의 모든 기기가 공인 IP 하나를 같이 쓰는 것이에요.</mark>

---

### 4-3. 가면 비유와 포트 번호

#### ① 가면 비유

교수님이 여기서 영상을 잠깐 멈추고 직접 고민해 보라고 하셨어요. 저도 멈추고 생각해 봤는데..!<br>
이건 **가면을 쓰는 상황**이랑 비슷해요. 공유기의 공인 IP라는 가면이 하나 있고, 안에는 서로 다른 조직원들이 있어요.<br>
조직원들이 밖이랑 얘기할 때 가면을 쓰면, 안에서는 구분되지만 밖에서는 다 같은 사람으로 보여요.

가면을 물리적으로 옮길 순 없으니까, 10.0.0.1이 밖으로 보낼 때 **source IP를 공인 주소로 바꿔 주면** 돼요.<br>
응답은 공인 IP로 돌아오니까 공유기가 다시 10.0.0.1로 바꿔 주면 되고요.

#### ② IP만으로는 부족해요

![IP만으로는 구분할 수 없다 → 포트 번호를 쓴다](/assets/img/major/computer-network/2026-11-26-컴퓨터%20네트워크%20%20%5BInternet%20Protocol%5D%20%5B2편%5D/2-30.png)

비슷한 시간에 10.0.0.2도 밖이랑 통신하면, 돌아온 두 packet의 destination IP가 똑같아서 누구 건지 모르잖아요.<br>
그래서 NAT를 만든 사람들이 <mark class="mint">포트 번호까지 써서 구분하기로</mark> 했어요. (포트 번호는 전송 계층 헤더에 있지만 편의상 같이 그렸어요.)

#### ③ 변환 과정

![NAT 변환: 나갈 때 바꾸고, 들어올 때 되돌린다](/assets/img/major/computer-network/2026-11-26-컴퓨터%20네트워크%20%20%5BInternet%20Protocol%5D%20%5B2편%5D/2-31.png)

1. **10.0.0.1:3345**가 HTTP 서버 **128.119.40.186:80**으로 packet을 보내요.
2. 공유기가 destination을 보고 밖으로 나가는 걸 알아요. 그대로 보내면 안 되니까 source를 **138.76.29.7:5001**로 바꾸고, 이 짝을 <mark class="pink">**NAT translation table**</mark>에 적어 둬요.
3. 서버는 S랑 D만 바꿔서 **138.76.29.7:5001**로 답장해요.
4. 공유기가 표를 보고 "5001번은 10.0.0.1의 3345였지!" 하고 **10.0.0.1:3345**로 바꿔서 넘겨줘요.

짠! 원래 프로그램으로 잘 돌아왔어요.<br>
이렇게 나갈 때마다 정보를 바꿔치기하는, 가면 쓰는 작업으로 주소를 바꾸는 게 **Network Address Translation**이에요.

---

### 4-4. NAT의 장점

장점은 슬라이드에 정리돼 있어요. 교수님이 하나하나 짚진 않았지만 **마음이 동하면 여기서도 시험 문제를 낼 수 있다**고 분명히 말씀하셨어요...

- **IP 공유:** 공인 IP 하나로 모든 기기가 써요. 사용자 입장에선 좋죠. ISP도 주소를 아낄 수 있지만, 원래 IP마다 돈을 받고 싶었던 ISP한테는 손해일 수도 있대요.
- **내부 주소를 자유롭게 변경:** 표는 packet이 나가고 들어올 때만 적어요. 그래서 안쪽 주소는 **밖에 안 알리고** 마음대로 바꿔도 돼요. (강의자료에는 내부 주소 안 바꾸고 ISP를 바꿀 수 있다는 장점도 있어요.)
- **보안:** 표에 없는 외부 접근은 안으로 넣어 줄 방법이 없어요. 밖에서 안쪽 기기에 **직접 접근할 수 없어요.**

>공유기의 **port forwarding**은 NAT의 역할이 아니에요.
> <br>밖에서 온 packet을 특정 기기로 넘겨주는 기능인데, 그건 각자 공부할 내용이래요. port forwarding을 안 쓰면 NAT 덕분에 오히려 보안이 좋아지는 셈이에요.
{:.warn}

---

### 4-5. NAT를 둘러싼 논란

반대로 NAT는 좀 이상한 부분이 있어서 논란도 많았어요.

![NAT 논란: 라우터가 4계층을 건드린다](/assets/img/major/computer-network/2026-11-26-컴퓨터%20네트워크%20%20%5BInternet%20Protocol%5D%20%5B2편%5D/2-32.png)

- **계층 위반:** 라우터는 3계층까지만 처리한다고 배웠는데, NAT는 **4계층 정보인 포트 번호**를 써요. 계층을 넘나들면 protocol layering을 만든 의미가 없어져요.
- **IPv6 보급 방해:** IPv6는 43억 개밖에 없는 주소 문제를 해결하려고 만든 거예요. 근데 싼 공유기만 달면 바로 해결되는데, IPv6는 전 세계 라우터를 다 바꿔야 하잖아요. 그러니 **IPv6를 굳이 쓸 이유가 없어져요.**
- **End-to-end argument 위반:** 네트워크 계층 장비가 포트 번호를 건드려요. 자세히는 안 다뤘어요.
- **NAT traversal 문제:** 토렌트 같은 **P2P** 앱은 한 컴퓨터가 클라이언트이면서 서버예요. 서버면 밖에서 아무 때나 들어올 수 있어야 하는데 NAT 뒤에는 마음대로 못 들어와요. 그래서 **NAT traversal** 기술이 따로 연구된대요. TCP 동시 개방(simultaneous open) 때 FYI로 잠깐 나왔던 단어예요!

네트워크 연구자 입장에서 NAT는 **기분이 복잡한 기술**이래요.<br>
공유기 보급엔 엄청 기여했지만, IPv6를 만든 사람들 입장에서는 세상을 한 세대 바꿀 기술이 NAT 때문에 못 퍼진 셈이니까요ㅜㅜ

>그래도 NAT는 지금 쓰이고 있고 앞으로도 남을 거래요(here to stay).
> <br>홈 네트워크로 설명했지만 **기관 네트워크**나 **4G/5G 셀룰러 네트워크**에서도 같은 문제가 생겨요. 환경마다 쓰는 방식이 조금씩 달라서, 통신사 쪽을 생각하면 여기 설명만으로는 부족할 수 있대요.
{:.note}

---

## Part 5. IPv6 터널링 (IPv6 Tunneling) [Optional]

>시험에 안 나와요! 개념만 가볍게 보고 갈게요.
{:.warn}

IPv4가 깔린 세상에서 IPv6를 쓰는 사람들이 있다고 해 볼게요.<br>
IPv6랑 IPv4는 직접 통신이 안 되는데, IPv6 컴퓨터끼리는 통신할 수 있어야 하잖아요. 문제는 중간에 **IPv4만 있는 구간**이 있을 수 있다는 거예요.

### 5-1. Tunneling: packet 안의 packet

![IPv6 tunneling: IPv4 datagram 안에 IPv6 datagram을 넣는다](/assets/img/major/computer-network/2026-11-26-컴퓨터%20네트워크%20%20%5BInternet%20Protocol%5D%20%5B2편%5D/2-33.png)

이걸 해결하는 게 <mark class="pink">**tunneling**</mark>이에요.<br>
<mark class="mint">IPv6 datagram을 IPv4 datagram 안에 넣어서(packet within a packet) IPv4인 척 보내고</mark>, IPv6랑 IPv4를 둘 다 아는 라우터 사이를 지나가게 해요.<br>
슬라이드 그림에서는 B랑 E 사이에 터널이 생겨서 A가 F까지 갈 수 있어요.

깊게 들어가면 꽤 재밌대요. 요즘 많이 쓰는 **VPN**도 결국 이걸 확장한 기술이라고 생각하면 돼요!

---

### 5-2. IPv6 보급 현황

구글 통계로는 구글에 접속하는 클라이언트 중 약 **40%** 가 IPv6를 써요(2023년).<br>
개발된 지 **25년이 넘었는데** 아직 이 정도래요...<br>
<mark>그 이유 중 하나가 바로 NAT였다는 것 정도는 기억해 두기!</mark>

---

## 요약

이번 글로 IP 파트는 일단 마무리예요. 두 영상 합쳐서 진짜 길었네요... 그래도 다 했다! 👏🏻👏🏻👏🏻

| 주제 | 핵심 아이디어 |
| --- | --- |
| 주소 배정 흐름 | classful → subnet(mask 하나) → VLSM(링크마다 다른 mask) → CIDR(인터넷 전체, 클래스 없음) |
| CIDR | 주소만으로는 block을 모름 → IP + /n을 항상 같이. /n이 1 커지면 block은 절반 |
| 주소 할당 | 2의 거듭제곱으로 올림, 앞에서부터 순서대로, 시작 주소는 block 크기로 나누어떨어짐 |
| Route aggregation | 계층적으로 준 인접 prefix 여러 개를 짧은 prefix 하나로 요약 (supernetting) |
| 특수 주소 | host ID 전부 0 = 네트워크, 전부 1 = broadcast(2ⁿ − 2), 127 = loopback, 0.0.0.0, 255.255.255.255 |
| 라우터 내부 | control plane(CPU, ms) / data plane(switching fabric·ASIC, ns), queueing delay는 주로 output port |
| Longest prefix matching | 가장 길게 맞는 prefix 우선, 구체적인 규칙 = 예외 |
| Direct vs indirect | IP 계층 기준으로 라우터를 거치는지. 스위치는 3계층에서 안 보임 |
| Next hop · gateway · default | 다음 라우터, 기관의 관문, 모르는 곳은 기본 라우터로 |
| Forwarding 기법 | route vs next-hop, network-specific(일반적, LPM과 짝), host-specific, default(0.0.0.0/0) |
| 호스트의 수신 처리 | 내 거면 protocol 필드로 위로, 아니면 forwarding, 버리면 ICMP |
| Forwarding table | Destination · Mask · Next hop · Interface, longest prefix matching, hop-by-hop |
| 공유기 | routing protocol(RIP, OSPF, BGP, IS-IS)을 보통 지원 안 함 |
| NAT | (사설 IP, 포트) ↔ (공인 IP, 새 포트)를 translation table로 변환 |
| NAT 논란 | 계층 위반, IPv6 보급 방해, end-to-end 위반, NAT traversal |
| [Optional] | multi-homed host, IPv6 tunneling (packet within a packet, VPN의 바탕) |

[중요한것!]

1. 주소 **block을 요구사항에 맞게 나누기** (2의 거듭제곱, 앞에서부터)
2. 그림 보고 **forwarding table 만들기** (default 줄 빠뜨리지 않기!)
3. **longest prefix matching**을 비트 단위로 손으로 풀기 (엔트리는 끝까지 다 확인!)
4. 테이블만 보고 **토폴로지 그리기** (모르는 구간은 구름으로)
5. NAT가 **포트 번호로 주소를 바꾸는 원리**와 장점·논란 설명하기

IP routing은 마지막 강의(13주차)에서 다시 나와요.<br>
다음 글에서는 **ARP랑 ICMP**를 정리해볼게용!

### 참고 자료

- 강의자료: 노희준, CSE3212 컴퓨터네트워크 Week 10. Internet Protocol (2), 인하대학교, 2026
- 강의 영상: Week 12-01 Internet Protocol (3), Week 12-02 Internet Protocol (4)
- B. A. Forouzan, TCP/IP Protocol Suite
- RFC 1878 (VLSM), RFC 4632 (CIDR), RFC 6890 (Special-Purpose Addresses), RFC 2008, RFC 1122
- Supernetwork: https://en.wikipedia.org/wiki/Supernetwork
