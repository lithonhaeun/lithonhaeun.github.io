---
title : 컴퓨터 네트워크 [IP Routing]
description: "라우터끼리 정보를 주고받아 forwarding table을 만드는 IP routing을 정리해요. AS와 intra·inter-AS routing, Dijkstra와 Bellman-Ford, 실제 캠퍼스와 데이터센터 네트워크까지 살펴봐요."
---

# IP Routing: 라우터는 길을 어떻게 정할까

## 들어가며

지난 글에서 HTTP랑 DNS를 봤죠?<br>
이번에는 다시 네트워크 계층으로 내려와서, IP 2편에서 나중으로 미뤄 뒀던 **IP routing**을 정리해볼게요!

IP forwarding을 볼 때 라우터는 forwarding table만 보고 packet을 내보낸다고 했었잖아요.<br>
그럼 그 표는 대체 누가, 어떻게 채우는 걸까요? 이번 글이 바로 그 이야기예요.

이번 글의 흐름은 이래요.

1. **Part 1 — Routing Protocols Basic:** "좋은" 경로란 뭘까, 그래프로 표현하기, 라우팅 알고리즘 분류
2. **Part 2 — Scalable Routing:** autonomous system(AS), intra-AS와 inter-AS routing, RIP · OSPF · BGP
3. **Part 3 — Link State: Dijkstra's Algorithm:** 알고리즘, 예제 손으로 풀기, 복잡도와 oscillation
4. **Part 4 — Distance Vector: Bellman-Ford:** Bellman-Ford equation, 정보가 퍼지는 방식, count-to-infinity
5. **Part 5 — Real Computer Network Examples:** 캠퍼스 네트워크와 데이터센터 네트워크

깊게 들어가면 대학원 수준까지 끝없이 넓어지는 분야라서, 여기서는 아주 간단한 상황만 이론 중심으로 볼 거예요.

>그림은 한 장에 핵심 하나씩 담아서 새로 그렸고, 문제들은 클로드한테 내달라고 부탁한 거예요!

---

## Part 1. 라우팅 프로토콜 기초 (Routing Protocols Basic)

### 1-1. Forwarding table은 누가 채울까

![Forwarding table을 채우는 세 가지 방법](/assets/img/major/computer-network/2026-12-06-컴퓨터-네트워크-ip-routing/ip-routing-1.png)

복습부터 할게요.<br>
라우터마다 **forwarding table**이 있고, packet이 도착할 때마다 목적지 주소를 보고 이 표에 따라 내보낸다고 했죠.

이 표를 채우는 방법은 크게 세 가지예요.

- <mark class="pink"><strong>수동 설정:</strong></mark> 관리자가 직접 한 줄씩 적는 거예요. 라우터가 두세 개뿐이면 이걸로도 충분해요.
- <mark class="pink"><strong>라우터끼리 정보 교환:</strong></mark> 라우터들이 서로 대화하면서 각자 표를 계산해요. 이번 글에서 볼 게 이거예요!
- <mark class="pink"><strong>SDN</strong></mark>(software-defined networking): 중앙에서 한꺼번에 계산해서 라우터들에게 내려 보내요. 요즘 데이터센터에서 많이 쓰는 방식이에요.

---

### 1-2. "좋은" 경로란 뭘까

> Routing protocol goal: determine "good" paths (equivalently, routes), from sending hosts to receiving host, through network of routers

라우팅 프로토콜의 목표는 <mark class="mint">보내는 호스트에서 받는 호스트까지, 라우터들을 거쳐 가는 "좋은" 경로를 정하는 것</mark>이에요.<br>
여기서 <mark class="pink"><strong>path</strong></mark>는 packet이 지나가는 라우터들의 순서예요.

근데 "좋은" 경로라는 게 생각보다 애매해요.<br>
길 찾기 앱을 떠올려 보면, 어떤 사람은 무조건 최단 거리가 좋고, 어떤 사람은 대중교통으로 편하게 가는 길이 좋잖아요.

네트워크도 똑같아요. **비용이 가장 적은 길**, **가장 빠른 길**, **가장 덜 붐비는 길** 중에 뭘 고를지는 관리자마다 생각이 달라요.<br>
그래서 routing은 네트워킹에서 "top-10" 안에 드는 어려운 문제라고 불린대요.

---

### 1-3. 그래프로 표현하기 (Graph abstraction)

그래도 엔지니어들이 쓸 수 있게 이론으로 만들어야겠죠?<br>
방법은 아주 간단해요. 자료구조 시간에 배운 **그래프**를 써요!

![Graph abstraction: 라우터는 node, 링크는 edge](/assets/img/major/computer-network/2026-12-06-컴퓨터-네트워크-ip-routing/ip-routing-2.png)

- <mark class="pink"><strong>node</strong></mark>(vertex) = 라우터
- <mark class="pink"><strong>edge</strong></mark> = 라우터와 라우터를 직접 잇는 링크
- <mark class="pink"><strong>link cost</strong></mark> c(a,b) = 그 링크로 packet을 보낼 때 드는 비용

직접 연결이 없으면 cost는 **무한대**(∞)예요. 그림에서 u와 z는 직접 이어져 있지 않으니까 c(u,z) = ∞예요.

이렇게 놓고 나면 "u에서 z로 가는 여러 경로 중에 <mark class="mint">지나가는 link cost의 합이 가장 작은 경로</mark>를 찾아라"라는 문제가 돼요.<br>
cost는 말 그대로 비용이니까, 이 글에서는 <mark>cost가 크면 안 좋은 링크</mark>라고 약속하고 갈게요.

#### ① Link cost는 어떻게 정할까

![Link cost를 정하는 세 가지 방법](/assets/img/major/computer-network/2026-12-06-컴퓨터-네트워크-ip-routing/ip-routing-3.png)

cost는 **network operator**(관리자)가 정해요. 예를 들면 이래요.

- **전부 1로:** 모든 링크를 똑같이 쳐요. 그러면 결국 몇 번 건너가는지(hop 수)를 세는 거랑 같아요.
- **bandwidth에 반비례:** 대역폭이 넓을수록 빨리 갈 가능성이 높으니까 cost를 작게 줘요.
- **혼잡에 반비례:** 이게 좀 헷갈려요.

>**"혼잡에 반비례"를 글자 그대로 읽으면 안 돼요**
> <br>혼잡이 심할수록 cost가 작아진다? 그럼 비용이라는 개념이랑 안 맞잖아요.
> <br>여기서 congestion은 **남은 bandwidth**(available bandwidth)로 읽어야 해요. 100 Mbps 링크에 다른 traffic이 이미 90 Mbps 흐르고 있으면, 내가 쓸 수 있는 건 겨우 10 Mbps예요. 이 남은 양에 반비례하게 cost를 주는 거예요.
{:.warn}

---

### 1-4. 라우팅 알고리즘 분류

라우터들이 정보를 주고받아서 좋은 경로를 찾으려면 정해진 절차, 즉 알고리즘이 필요하겠죠?<br>
라우팅 알고리즘은 축 두 개로 나눠서 4분면으로 정리해요.

![Routing algorithm 분류: 두 개의 축](/assets/img/major/computer-network/2026-12-06-컴퓨터-네트워크-ip-routing/ip-routing-4.png)

#### ① 세로축: global vs decentralized

<mark class="mint">라우팅 문제를 풀 때 모은 정보가 완전한가, 아닌가</mark>로 나눠요.

- <mark class="pink"><strong>global</strong></mark>: 모든 라우터가 전체 topology와 link cost를 다 알고 있다고 가정하고 최적 경로를 계산해요.
  - 각 라우터가 자기 링크 정보를 다른 라우터들에게 **flooding**해요. 홍수 나듯이 쫙 뿌려 버리는 거예요.
  - 링크 상태(link state)를 뿌린다고 해서 <mark class="pink"><strong>link state 알고리즘</strong></mark>이라고 불러요.
  - 정보를 정확하게 모으는 데 초기 비용이 들지만, 그렇게 세팅한 값은 최적 경로를 담고 있어요.
- <mark class="pink"><strong>decentralized</strong></mark>: 처음엔 바로 붙어 있는 이웃까지의 cost만 알아요.
  - 그래도 자기가 아는 범위 안에서 "어디까지 가는 데 얼마쯤"이라는 거리 추정값을 갖고 있어요. 이걸 이웃과 주고받으면서 반복해서 고쳐 나가요.
  - 이 거리 추정값 묶음을 **distance vector**라고 해서, <mark class="pink"><strong>distance vector 알고리즘</strong></mark>이라고 불러요.

대표 알고리즘도 같이 외워 두면 좋아요.

| 분류 | 이름 | 대표 알고리즘 |
| --- | --- | --- |
| global | link state | **Dijkstra** |
| decentralized | distance vector | **Bellman-Ford** |

Dijkstra는 알고리즘 과목에서 최단 경로 알고리즘으로 많이 봤을 거예요.<br>
Bellman-Ford도 최단 경로로 유명하지만, 이렇게 **분산(decentralized) 버전**으로는 잘 안 배워요.

#### ② 가로축: static vs dynamic

<mark class="mint">link cost와 경로가 얼마나 빨리 바뀌는가</mark>로 나눠요.<br>
경로를 계산하는 동안 상황이 바뀌어 버리면, 다 계산했을 땐 이미 쓸모없는 답일 수도 있잖아요.

- <mark class="pink"><strong>static</strong></mark>: 경로가 천천히 바뀐다고 가정해요. 예를 들어 "하루에 한 번만 다시 계산하자"는 건, 하루 정도로는 경로가 별로 안 바뀐다고 판단한 거예요.
- <mark class="pink"><strong>dynamic</strong></mark>: 경로가 자주 바뀌어요. 드론 편대로 만든 military network나 차량끼리 만든 네트워크처럼 기기가 계속 움직이면 최적 경로도 시시각각 바뀌어요. 그래서 주기적으로, 또는 link cost가 바뀔 때마다 빠르게 대응해야 해요.

>Dijkstra와 Bellman-Ford는 학부 수준에서 보는 대표 예시일 뿐이에요. 네트워크 경로 최적화는 엄청 넓은 분야라서, 이런 **큰 틀이 있다**는 것만큼은 꼭 기억하기!
{:.note}

---

## Part 2. 확장 가능한 라우팅 (Scalable Routing)

### 2-1. 지금까지는 이상적인 가정

지금까지 본 건 그냥 "라우터들이 있고, 그 라우터들의 라우팅 알고리즘"이에요. 현실 인터넷이랑은 거리가 꽤 멀어요.

![지금까지는 이상적인 가정, 현실의 인터넷은 다르다](/assets/img/major/computer-network/2026-12-06-컴퓨터-네트워크-ip-routing/ip-routing-5.png)

- **모든 라우터가 똑같다?** 아니에요. core router를 검색해 보면 거의 집채만 해요. 랙(rack) 크기의 엄청 큰 장비예요. 반면에 집에 있는 유무선 공유기도 라우터라고 불러요(미국에선 실제로 wireless router라고 해요). 이름만 같지 전혀 다른 급이죠.
- **네트워크가 평평(flat)하다?** forwarding을 볼 때 네트워크는 **계층 구조**가 맞다고 했었죠. 근데 앞에서는 그냥 평평한 그래프 하나로 놓고 봤어요.

그래서 뒤에 나올 Dijkstra나 Bellman-Ford가 <mark>전체 인터넷에 그대로 쓰인다는 뜻이 절대 아니에요.</mark><br>
예를 들어 학교 안에 라우터가 10개쯤 있을 때 쓸 수 있는 알고리즘 정도로 생각하면 돼요.

현실 인터넷에서 꼭 풀어야 하는 문제는 두 가지예요.

- <mark class="pink"><strong>scale:</strong></mark> 목적지가 수십억 개예요. 표에 다 담을 수도 없고, 표를 주고받는 것만으로 링크가 마비될 거예요. 그래서 라우팅 테이블에는 호스트 하나하나가 아니라 <strong>네트워크 주소</strong>를 담는다고 했었죠(CIDR).
- <mark class="pink"><strong>administrative autonomy:</strong></mark> 인터넷은 <strong>network of networks</strong>예요. 네트워크마다 운영자가 따로 있고, 각자 자기가 생각하는 최적의 라우팅이 있어요. 이게 서로 충돌할 수밖에 없는데, 적어도 <mark class="mint">자기 영역 안에서 어떻게 라우팅할지는 존중</mark>해 줘야 해요.

---

### 2-2. Autonomous system (AS)

이 두 문제를 풀려고 나온 개념이 <mark class="pink"><strong>autonomous system</strong></mark>(AS, 자율 시스템)이에요. domain이라고도 불러요.

> aggregate routers into regions known as "autonomous systems" (AS) (a.k.a. "domains")

예를 들어 인하대라는 기관이 "여기 있는 라우터들은 우리가 이렇게 관리하겠다"고 논리적으로 묶어 놓으면, 그 하나의 entity가 AS예요.

![Autonomous system: 라우터를 관리 단위로 묶는다](/assets/img/major/computer-network/2026-12-06-컴퓨터-네트워크-ip-routing/ip-routing-6.png)

- <mark class="pink"><strong>intra-AS routing</strong></mark>(intra-domain): <strong>같은 AS 안</strong>의 라우터끼리 하는 라우팅이에요. AS 안의 라우터는 모두 같은 intra-domain 프로토콜을 써야 하고, AS가 다르면 다른 프로토콜을 써도 돼요.
- <mark class="pink"><strong>inter-AS routing</strong></mark>(inter-domain): <strong>AS와 AS 사이</strong>의 라우팅이에요. 자치 영역들이 모여서 결국 인터넷이라는 커뮤니티를 이루니까, 도메인끼리 어떻게 길을 찾을지도 정해야 해요.
- <mark class="pink"><strong>gateway router</strong></mark>: 자기 AS의 <strong>가장자리</strong>에 있으면서 다른 AS의 라우터와 링크로 연결된 라우터예요. 그래서 inter-AS routing이랑 intra-AS routing을 둘 다 해요.

>IP forwarding에서 default router를 gateway라고도 불렀었죠? AS 관점에서는 <mark class="mint">AS 바깥으로 나가는 경계의 라우터</mark>를 gateway router라고 부른다는 것도 알아 두기!
{:.tip}

#### ① 실제 AS 하나 찾아보기

AS는 실제로 큰 기관마다 이미 번호가 붙어 있어요.<br>
"인하대 AS number"를 검색해 보면 이런 정보가 나와요.

![실제 AS 하나 들여다보기: 인하대학교 = AS9317](/assets/img/major/computer-network/2026-12-06-컴퓨터-네트워크-ip-routing/ip-routing-7.png)

인하대학교는 **AS9317**이에요!<br>
IPv4 주소가 약 **8만 5천 개** 할당돼 있고, 등록 기관이 **APNIC**이라서 아시아·태평양 네트워크에 속해요. 용도는 교육용(Education)이에요.<br>
와 우리 학교 IP가 8만 개가 넘는다니 많네요..

>찾아보니 바깥과는 KREONET(AS1237), KT(AS4766) 같은 AS와 연결돼 있더라구요. 이 연결이 바로 inter-AS routing이 일어나는 곳이에요.
{:.note}

---

### 2-3. Forwarding table은 두 routing이 같이 만든다

그럼 라우터의 forwarding table은 결국 어떻게 만들어질까요?<br>
<mark>라우팅 알고리즘 하나로 되는 게 아니라, 여러 개가 같이 작용한 결과예요.</mark>

![Forwarding table은 두 routing이 같이 만든다](/assets/img/major/computer-network/2026-12-06-컴퓨터-네트워크-ip-routing/ip-routing-8.png)

- **AS 안의 목적지:** intra-AS routing이 정해요.
- **AS 밖의 목적지:** inter-AS routing과 intra-AS routing이 같이 정해요.

AS1 안의 라우터가 AS1 바깥으로 가는 datagram을 받았다고 해볼게요.<br>
gateway router 쪽으로 보내야 하는 건 알겠는데, 1a로 갈지 1b로 갈지는 어떻게 알까요?

그래서 AS1의 inter-domain routing은 이 두 가지를 해야 해요.

1. 어떤 목적지는 AS2를 통해, 어떤 목적지는 AS3를 통해 갈 수 있는지 **알아내기**
2. 이 도달 가능 정보(reachability)를 AS1 안의 **모든 라우터에게 퍼뜨리기**

그러고 나면 "AS2 너머는 1b 쪽으로"는 inter-AS가, "1b까지 가는 길"은 intra-AS가 정해 주는 거예요.

참고로 라우터가 두세 개뿐인 작은 AS라면, 내부는 그냥 관리자가 수동으로 세팅해도 돼요.

---

### 2-4. 왜 intra-AS와 inter-AS를 따로 둘까

![왜 intra-AS와 inter-AS를 따로 둘까](/assets/img/major/computer-network/2026-12-06-컴퓨터-네트워크-ip-routing/ip-routing-9.png)

inter-AS routing은 <mark class="mint">서로 다른 문화를 가진 집단끼리 교류하는 것</mark>이랑 비슷해요.<br>
그래서 비용이나 기술 면에서 제일 좋은 경로가 정답이 아닐 수 있어요.

두 나라가 무역을 한다고 생각해 보면 쉬워요.<br>
비용만 보면 가장 가까운 항구끼리 최단 경로로 가는 게 제일 좋겠죠? 근데 정책 때문에 그 길을 못 쓰는 경우가 있어요.<br>
우리나라도 북한이랑 맞닿아 있어서 북한을 거쳐 가는 육로를 못 쓰잖아요. 네트워크에서도 똑같은 일이 생겨요.

| | intra-AS | inter-AS |
| --- | --- | --- |
| **policy** | 관리자가 한 명이라 거의 문제 안 됨 | 내 traffic이 어디로 갈지, 누가 내 네트워크를 지나갈지 직접 통제하고 싶다 |
| **scale** | 계층적 라우팅 덕분에 표 크기와 update traffic이 줄어요 | (같음) |
| **performance** | 성능에 집중할 수 있음 | <mark>policy가 성능보다 우선</mark> |

>inter-AS routing은 **기술·경제적인 최단 경로만 따지는 게 아니라 정책(policy)이 들어간다**는 것, 각 기관이 해 줄 수 있는 범위 안에서 규칙을 정하고 그 정책을 반영한 정보를 서로 공유한다는 것 정도만 이해하면 충분하대요.
{:.check}

---

### 2-5. Intra-AS routing 프로토콜

intra-AS routing에서는 Dijkstra나 Bellman-Ford 같은 알고리즘을 관리자가 골라서 돌려요.<br>
근데 라우터끼리 정보를 주고받으려면 알고리즘만으로는 안 되고, 정해진 형식으로 대화해야겠죠? 이걸 <mark class="pink"><strong>routing protocol</strong></mark>이라고 해요.

![정보를 누구에게 뿌리나: link state vs distance vector](/assets/img/major/computer-network/2026-12-06-컴퓨터-네트워크-ip-routing/ip-routing-10.png)

| 프로토콜 | 방식 | 특징 |
| --- | --- | --- |
| **RIP** (Routing Information Protocol) | distance vector (Bellman-Ford 기반) | 30초마다 이웃에게 DV를 보냄. 한때 제일 많이 썼지만 문제가 발견돼서 지금은 잘 안 씀 |
| **EIGRP** (Enhanced Interior Gateway Routing Protocol) | distance vector | Cisco가 만든 프로토콜. 수십 년 동안 Cisco 장비 전용이었다가 2013년에 공개됨 (RFC 7868) |
| **OSPF** (Open Shortest Path First) | link state | 이름부터 Dijkstra 느낌! link state 쪽 대표예요 |
| **IS-IS** | link state | ISO 표준이고, 사실상 OSPF랑 거의 같아요 |

>**"이웃"이라는 말에 주의!**
> <br>link state는 같은 AS 안의 **모든** 라우터가 들을 수 있게 flooding해요.
> <br>distance vector는 **바로 이웃한 라우터에게만** 보내요. 이 차이 헷갈리지 않기!
{:.warn}

Cisco는 네트워크 장비 쪽에서 거의 최고봉인 회사예요. 실무로 가면 계속 마주칠 이름이에요.

---

### 2-6. Inter-AS routing 프로토콜: BGP

AS 사이에서는 <mark class="pink"><strong>BGP</strong></mark>(Border Gateway Protocol)가 사실상(de facto) 전 세계 표준이에요.<br>
"인터넷을 하나로 붙여 주는 접착제"라고 불릴 정도예요.

BGP로 AS는 이런 걸 할 수 있어요.

- 이웃 AS에게서 "어떤 목적지 네트워크에 갈 수 있는지" 정보를 받아요 (**eBGP**)
- 그 정보와 **policy**를 바탕으로 다른 네트워크로 가는 경로를 정해요
- 받은 정보를 AS 안의 모든 라우터에게 퍼뜨려요 (**iBGP**)
- 내가 갈 수 있는 목적지를 이웃 네트워크에 알려요 (**advertise**). "나 여기 있고, 여기까지 갈 수 있어!" 하는 느낌이에요.

eBGP, iBGP의 자세한 동작은 여기서는 따로 다루지 않을게요.

---

## Part 3. Link state: Dijkstra 알고리즘 (Dijkstra's Link-State Routing Algorithm)

이제 intra-domain routing 알고리즘 두 개를 제대로 볼 차례예요.

>**시험 관련!**
> <br>기말고사에서 Dijkstra와 Bellman-Ford 중 하나는 문제로 나올 수 있대요. 지금까지 많이 나왔다고 해요.
> <br>알고리즘 과목에서 Dijkstra를 배웠다면, 여기 나오는 **표현 방법과 용어**로 다시 정리해 두는 걸 추천해요.
{:.warn}

### 3-1. 특징과 notation

Dijkstra 기반 link state routing은 이런 특징이 있어요.

- <mark class="pink"><strong>centralized:</strong></mark> 네트워크 topology와 link cost를 <strong>모든 node가 정확하게 안다</strong>고 가정해요. link state broadcast로 모든 node가 같은 정보를 가져요. 각 라우터는 같은 visibility를 갖고 같은 알고리즘을 돌려서 경로를 정해요.
- 한 node(**source**)에서 다른 모든 node까지의 <mark class="pink"><strong>least-cost path</strong></mark>를 계산해요. 그 결과가 곧 그 node의 forwarding table이 돼요.
- <mark class="pink"><strong>iterative:</strong></mark> <mark>k번 반복하면 k개 목적지까지의 least-cost path가 확정돼요.</mark> 이 성질 기억해 두기!

path의 cost는 path를 이루는 링크들의 cost를 다 더한 값이에요.

알고리즘에 쓰는 기호도 정리할게요. 처음 보면 바로 안 들어올 텐데, 기호만 먼저 외우고 나면 알고리즘 자체는 진짜 쉬워요.

- **c(x,y):** node x에서 y로 가는 direct link cost. 직접 이웃이 아니면 ∞예요.
- **D(v):** source에서 v까지의 least-cost path cost의 **현재 추정값**이에요. 끝나면 정확한 값이 되지만, 중간에는 지금까지 모은 정보로만 판단한 거라서 부정확할 수 있어요.
- **p(v):** source에서 v로 가는 경로에서 **v 바로 직전에 들르는 node** (predecessor)예요.
- **N':** least-cost path가 **확실하게 정해진** node들의 집합이에요.

---

### 3-2. 알고리즘

```
1  Initialization:
2    N' = {u}                     /* u에서 다른 모든 node까지 계산 */
3    for all nodes v
4      if v adjacent to u          /* 처음엔 바로 이웃까지의 cost만 앎 */
5        then D(v) = c(u,v)        /* 하지만 최소가 아닐 수도 있음! */
6        else D(v) = ∞
7
8  Loop
9    find w not in N' such that D(w) is a minimum
10   add w to N'
11   update D(v) for all v adjacent to w and not in N':
12     D(v) = min( D(v), D(w) + c(w,v) )
13   /* v까지의 새 최소 cost = 기존 값 vs (w까지의 확정 cost + w→v cost) */
15 until all nodes in N'
```

#### ① 초기화 (1~6번 줄)

알고리즘을 돌리는 node를 source **u**라고 할게요.<br>
자기 자신까지의 비용은 0이니까 N'에 u를 넣고 시작해요.

그다음 모든 node v에 대해서,
- v가 u의 **이웃**이면 D(v) = c(u,v)로 적어요. 자기한테 바로 붙어 있는 라우터까지의 비용을 모를 리가 없잖아요.
- 이웃이 아니면 모르니까, "가는 길이 없는 것 같다"는 뜻으로 **무한대**(∞)를 적어요.

근데 이웃이라고 해서 direct link가 최단이라는 보장이 있을까요? 아니에요!

![초기화 값은 추정값일 뿐](/assets/img/major/computer-network/2026-12-06-컴퓨터-네트워크-ip-routing/ip-routing-11.png)

u–v 링크가 100, u–w가 10, w–v가 10이라고 해볼게요.<br>
처음에 u는 D(v) = 100이라고 적어요. 근데 w를 거쳐 가면 10 + 10 = **20**이니까 훨씬 싸죠.<br>
그래서 초기값은 어디까지나 <mark class="mint">지금 아는 정보로 적어 둔 추정값</mark>이에요.

#### ② Loop (9~12번 줄)

루프는 **N'에 모든 node가 들어가면** 끝나요.<br>
한 번 돌 때마다 node 하나의 최단 경로가 확정되니까, 자기 자신을 빼고 node가 n개면 <mark>정확히 n번 돌고 끝나요.</mark>

- **9~10번 줄:** N'에 없는 node 중에 **D가 가장 작은 w**를 찾아서 N'에 넣어요.<br>
  위 그림에서 N' = {u}이고 D(v) = 100, D(w) = 10이니까 w가 뽑혀요.<br>
  다른 후보들은 전부 이것보다 크니까, <mark class="mint">w의 값은 더 이상 개선될 여지가 없다</mark>는 뜻이에요.
- **11~12번 줄:** 방금 넣은 w의 이웃 중 N'에 없는 v에 대해 D(v)를 고쳐요.<br>
  "기존에 알던 v까지의 길" vs "확정된 w까지의 길 + w→v 링크" 중에 작은 걸로요.<br>
  그림에서는 D(v) = min(100, 10 + 10) = **20**이 돼요.

이걸 계속 반복하면 돼요.<br>
<mark class="mint">N'이라는 세력이 한 node씩 넓어지고, 새로 들어온 node 주변만 추정값을 다시 고치는</mark> 구조예요.

>**영주가 도시를 점령해 나간다고 생각하면 쉬워요**
> <br>한 도시의 영주가 주변 도시를 점령하는데, 군대를 보내는 건 비용이 드니까 최대한 싸게 가고 싶어요.
> <br>처음엔 바로 옆 도시들(거리 1, 2, 5) 중 제일 가까운 곳부터 점령해요. 그러고 나면 새로 점령한 도시 기준으로 갈 수 있는 곳들의 거리를 다시 알아보고(먼 도시는 아직 잘 모르니까), 아직 점령 안 한 곳 중 제일 가까운 곳을 다음 목표로 삼아요.
> <br>이걸 알고리즘으로 만든 게 Dijkstra예요. 비유가 편하면 이렇게 기억하고, 아니면 위의 정형화된 방식으로 외워도 돼요!
{:.tip}

---

### 3-3. 예제 손으로 풀기

1-3의 그래프로 u에서 출발해 볼게요.

![Dijkstra 예제: u에서 모든 node까지](/assets/img/major/computer-network/2026-12-06-컴퓨터-네트워크-ip-routing/ip-routing-12.png)

표로 정리하면 이래요. 칸 안은 **D, p** 순서예요.

| step | N' | D(v), p(v) | D(w), p(w) | D(x), p(x) | D(y), p(y) | D(z), p(z) |
| --- | --- | --- | --- | --- | --- | --- |
| 0 | u | 2, u | 5, u | **1, u** | ∞ | ∞ |
| 1 | ux | 2, u | 4, x | | **2, x** | ∞ |
| 2 | uxy | **2, u** | 3, y | | | 4, y |
| 3 | uxyv | | **3, y** | | | 4, y |
| 4 | uxyvw | | | | | **4, y** |
| 5 | uxyvwz | | | | | |

- **step 0:** u의 이웃 v, w, x는 link cost 그대로, y와 z는 ∞예요. 처음 값이니까 p는 전부 u예요.
- **step 1:** D가 가장 작은 **x**(1)를 넣어요. x의 이웃 v, w, y를 고쳐요.
  - D(v) = min(2, 1+2) = 2 → 그대로
  - D(w) = min(5, 1+3) = **4** → x를 거치는 게 더 싸요! p(w) = x
  - D(y) = min(∞, 1+1) = **2** → p(y) = x
- **step 2:** v와 y가 둘 다 2예요. 이렇게 같으면 아무거나 골라도 돼요. 여기서는 **y**를 골랐어요. y의 이웃 w, z를 고쳐요(x는 이미 N'에 있어요).
  - D(w) = min(4, 2+1) = **3**, p(w) = y
  - D(z) = min(∞, 2+2) = **4**, p(z) = y
- **step 3:** **v**(2)를 넣어요. D(w) = min(3, 2+3) = 3 → 바뀐 게 없네요. v를 거쳐 가는 건 별로인가 봐요.
- **step 4:** **w**(3)를 넣어요. D(z) = min(4, 3+5) = 4 → 역시 그대로예요. 기존 게 더 싸다는 거죠.
- **step 5:** **z**(4)까지 들어가면 N'에 모든 node가 들어갔으니까 끝!

node가 u 빼고 5개라서 딱 5번 돌았어요. 앞에서 말한 그대로네요.

---

### 3-4. Predecessor로 경로와 forwarding table 만들기

알고리즘 설명할 때 p 얘기는 거의 안 했죠?<br>
사실 Dijkstra를 그냥 돌리기만 하면 predecessor는 없어도 돼요. 근데 <mark class="mint">어느 경로로 가는지 알려면 꼭 필요해요.</mark>

![predecessor를 따라가면 tree, tree의 첫 링크가 forwarding table](/assets/img/major/computer-network/2026-12-06-컴퓨터-네트워크-ip-routing/ip-routing-13.png)

z로 가는 경로를 거꾸로 따라가 볼게요.

- p(z) = y → z 직전엔 y
- p(y) = x → y 직전엔 x
- p(x) = u → 출발점 도착!

그래서 **u → x → y → z**, cost는 4예요.

predecessor를 화살표로 그리면 항상 **tree** 모양이 나와요. 이걸 <mark class="pink"><strong>least-cost-path tree</strong></mark>라고 해요.<br>
그리고 u 입장에서는 결국 v 아니면 x 중 하나로 보내야 하잖아요?<br>
<mark>tree에서 각 목적지로 가는 첫 번째 링크</mark>를 적으면 그대로 forwarding table이에요. v만 (u,v)로 바로 가고, 나머지는 전부 (u,x)로 보내요.

>알고리즘 과목에서는 최단 경로의 **비용**만 계산하고 넘어가는 경우가 많아서 predecessor를 놓치기 쉬워요. 라우팅에서는 경로를 알아야 하니까 꼭 같이 챙기기!
{:.warn}

---

### 3-5. 복잡도

#### ① Algorithm complexity

node가 n개면 최대 n번 반복하고, 매번 N'에 없는 node 중 제일 작은 걸 찾아야 해요.<br>
그래서 비교가 n(n+1)/2번, 최악의 경우 <mark class="pink"><strong>O(n²)</strong></mark>이에요.

실제로는 이렇게 구현하는 경우가 별로 없고, priority queue를 쓰면 `O(n log n)`까지 줄일 수 있어요.

>O(n log n) 구현은 여기서 중요한 포인트가 아니라서 **시험에 안 나와요!**
{:.warn}

#### ② Message complexity

알고리즘으로 보면 time complexity가 중요하지만, 네트워크에서는 <mark class="mint">알고리즘을 돌리려고 주고받는 메시지도 비용</mark>이에요.<br>
그래서 메시지 개수를 세는 <mark class="pink"><strong>message complexity</strong></mark>로도 분석해요.

- link state는 각 라우터가 자기 link state 정보를 다른 n개 라우터에게 broadcast해야 해요.
- broadcast를 잘 구현하면(예를 들어 tree를 미리 만들어 두고 정해진 길로 뿌리면) 메시지 하나를 퍼뜨리는 데 `O(n)`번 링크를 건너요.
- 이걸 라우터 n개가 다 하니까 전체는 `O(n²)`이에요.

broadcast 알고리즘 자체는 분산 알고리즘처럼 대학원 수준에서 제대로 다루는 내용이라, 여기서는 <mark>정보를 퍼뜨리는 데 n²만큼 비용이 들 수 있다</mark>는 것만 기억하면 돼요.

>이 부분을 A부터 Z까지 하나하나 다 외울 필요는 없대요. 시험에서 이걸 전부 묻지는 않는대요!
{:.note}

---

### 3-6. Oscillation: Dijkstra가 항상 좋기만 할까

이것도 어려운 문제라서 느낌만 잡고 갈게요.

알고리즘 과목에서는 입력이 늘 똑같이 주어지고 안 바뀌니까, 출력도 늘 똑같이 나와요. 그래서 채점이 되죠.<br>
근데 네트워크에서는 cost가 상황에 따라 바뀌어야 하는 경우가 있어요.

bandwidth로 cost를 정하면 링크 용량은 고정이니까 괜찮아요.<br>
그런데 앞에서 본 **available bandwidth**로 정하면? 다른 사람들이 보내는 traffic이 계속 달라지니까 매초, 매분 cost가 바뀌어요.

![Route oscillation: link cost가 traffic 양에 따라 바뀌면](/assets/img/major/computer-network/2026-12-06-컴퓨터-네트워크-ip-routing/ip-routing-14.png)

이런 상황에서 Dijkstra를 반복해서 돌리면 <mark class="pink"><strong>route oscillation</strong></mark>이 생길 수 있어요.

1. 한가한 경로가 보여서 다들 그쪽으로 방향을 바꿔요.
2. 그러면 그쪽이 붐벼서 cost가 올라가요.
3. 다시 계산하면 이번엔 반대쪽이 한가하니까 또 다 같이 반대로 가요.
4. 그러면 또... 무한 반복!

<mark class="mint">forwarding table이 계속 바뀐다</mark>는 건, 같은 목적지로 보내도 이번이랑 다음이 다른 경로로 갈 수 있다는 뜻이에요.<br>
해외 배송이 어떨 땐 비행기로 하루 만에 오고, 어떨 땐 배로 10일 걸리는데 내가 고를 수도 없다면 곤란하겠죠? 이런 불확실성은 네트워크를 못 믿게 만들어요.

>원래 예시는 node 4개(a, b, c, d)에서 목적지 a로 가는 traffic이 세 node에서 각각 1, e(<1), 1만큼 들어오는 상황이에요. link cost가 **방향마다 다르고, traffic 양에 따라** 정해져서, 경로를 바꿀 때마다 cost가 뒤집혀요. 관심 있으면 직접 따라가 보세요!
{:.note}

---

## Part 4. Distance vector: Bellman-Ford 알고리즘 (Distance Vector Algorithm)

### 4-1. Bellman-Ford equation

distance vector는 쉬워요. Dijkstra보다도 훨씬 쉬워요!<br>
아주 직관적인 식 하나(**Bellman-Ford equation**, dynamic programming)를 바탕으로 해요.

먼저 기호 하나만 정할게요.

- **D_x(y):** x에서 y까지 least-cost path의 cost

그러면 이 식이 항상 성립해요.

> D_x(y) = min_v { c(x,v) + D_v(y) }

<mark class="mint">x의 모든 이웃 v에 대해, "x→v 링크 cost + v에서 y까지의 최소 cost"를 구하고, 그중 가장 작은 값</mark>이 x에서 y까지의 최소 cost라는 뜻이에요.

>**인천에서 부산 가기**
> <br>인천에서 부산은 너무 멀어서 최단 경로를 자세히는 몰라요.
> <br>근데 서울을 거쳐 가는 길, 시흥을 거쳐 가는 길, 일산을 거쳐 가는 길이 있겠죠. 인천에서 서울·시흥·일산까지의 거리는 정확히 알아요(link cost).
> <br>그럼 "서울아, 부산까지 얼마야?", "시흥아 알려 줘", "일산아 알려 줘" 해서 값을 받고, 내가 아는 거리랑 더해서 제일 작은 걸 고르면 돼요. 이게 최단 경로라는 건 의심할 필요가 없어요!
{:.tip}

![Bellman-Ford equation: 이웃에게 물어보고, 더해서, 제일 작은 것](/assets/img/major/computer-network/2026-12-06-컴퓨터-네트워크-ip-routing/ip-routing-15.png)

1-3 그래프로 해볼게요. u의 이웃 v, x, w가 z까지의 cost를 D_v(z) = 5, D_x(z) = 3, D_w(z) = 3으로 알고 있다면

- via v: 2 + 5 = 7
- via x: 1 + 3 = **4**
- via w: 5 + 3 = 8

그래서 D_u(z) = **4**예요. Dijkstra로 구한 값이랑 똑같죠?<br>
그리고 <mark>최솟값을 만든 이웃(x)이 곧 z로 가는 next hop</mark>이에요. forwarding table에 바로 쓸 수 있어요!

---

### 4-2. 값이 처음엔 틀려도 괜찮을까?

문제가 하나 있어요.<br>
이웃에게 받아 온 D 값이 정확하면 아무 문제가 없는데, 처음 라우터를 켰을 때 그 값이 정확하다는 보장은 없잖아요.

그런데 중요한 건, Bellman-Ford는 <mark class="mint">처음 값이 좀 틀려도 같은 방식으로 계속 고쳐 나가면, 몇 가지 자연스러운 조건에서 결국 정답으로 수렴한다</mark>는 게 증명돼 있어요.<br>
이걸 그대로 구현한 게 distance vector 알고리즘이에요.

#### ① Key idea

- 각 node는 가끔씩 **자기 distance vector 추정값을 이웃에게** 보내요.
- 이웃에게서 새 DV를 받으면 Bellman-Ford equation으로 **자기 DV를 고쳐요.**
- 고쳤더니 어떤 목적지까지의 값이 바뀌었으면, 그때 **이웃에게 알려요.**

> D_x(y) ← min_v { c(x,v) + D_v(y) }  for each node y ∊ N

이 방식은 이런 성질이 있어요.

- <mark class="pink"><strong>iterative, asynchronous:</strong></mark> 내 링크 cost가 바뀌거나 이웃에게서 DV 메시지가 오면 그때 한 번씩 계산해요. 모두가 박자를 맞출 필요가 없어요.
- <mark class="pink"><strong>distributed, self-stopping:</strong></mark> 내 DV가 바뀔 때만 이웃에게 알리고, 이웃도 필요할 때만 또 알려요. <mark>알림이 안 오면 아무것도 안 해요.</mark> 그래서 알아서 멈춰요.

#### ② 정보는 한 hop씩 퍼진다

![Distance vector: 정보는 한 번에 한 hop씩 퍼진다](/assets/img/major/computer-network/2026-12-06-컴퓨터-네트워크-ip-routing/ip-routing-16.png)

node 9개가 격자로 이어진 예시예요(c–f 링크는 없어요).<br>
t = 0에 c가 가진 정보는 c에만 있어요. 한 번 주고받을 때마다 딱 한 hop씩 더 멀리 퍼져요.

- t = 1: b까지
- t = 2: a, e까지
- t = 3: d, f, h까지
- t = 4: g, i까지

network science 쪽에서는 이걸 **information diffusion** 관점으로 분석하기도 한대요. 재밌어 보이지만 여기서는 패스!

>뒤에 이어지는 DV 계산 예제들은 개념을 확인하기 위한 예시예요. 하나하나 다 풀어 보기보다 **이웃끼리 DV를 주고받으며 고쳐 나간다**는 개념만 이해하면 충분해요.
{:.note}

---

### 4-3. Good news travels fast, bad news travels slow

distance vector의 유명한 특징이 있어요.

![Good news travels fast, bad news travels slow](/assets/img/major/computer-network/2026-12-06-컴퓨터-네트워크-ip-routing/ip-routing-17.png)

#### ① Good news travels fast

x–y–z 세 node가 있고 c(x,y) = 4, c(y,z) = 1, c(x,z) = 50이에요.<br>
여기서 x–y 링크 cost가 4 → **1**로 좋아졌다고 해볼게요.

- **t0:** y가 바뀐 걸 알아채고 DV를 고친 다음 이웃에게 알려요.
- **t1:** z가 받아서 x까지의 cost를 min(50, 1 + 1) = 2로 고치고 이웃에게 알려요.
- **t2:** y가 z의 메시지를 받는데, 자기 값은 안 바뀌어요. 그래서 더 안 보내요. 끝!

이웃이 "더 빠른 길 있어!"라고 알려 주면 Bellman-Ford equation에 바로 반영되니까, <mark class="mint">좋은 소식은 엄청 빨리 퍼져요.</mark>

#### ② Bad news travels slow: count-to-infinity

거꾸로 말하면 나쁜 소식은 느리게 퍼진다는 뜻이에요.<br>
x–y 링크 cost가 4 → **60**으로 확 나빠졌다고 해볼게요.

- y는 x까지 직접 가면 60인데, z가 아까 "나 x까지 5야"라고 했었죠. 그래서 "z 거치면 1 + 5 = 6!"이라고 고치고 z에게 알려요.
- z는 "y 거치면 1 + 6 = 7"로 고치고 y에게 알려요.
- y는 "z 거치면 1 + 7 = 8", z는 9, y는 10, ...

근데 z가 말한 5는 원래 **y를 거쳐서** 간 값이었어요. 둘이 서로를 보고 있는 거예요!<br>
z의 값이 직접 링크 cost 50을 넘어설 때까지 이 핑퐁이 **44번**이나 이어져요. 아따 길다!

이게 <mark class="pink"><strong>count-to-infinity problem</strong></mark>이에요.<br>
알고리즘에 "경로가 나빠졌다"는 걸 빠르게 반영하는 부분이 없어서 생기는 문제예요.<br>
교통사고가 났는데 그걸 모르는 사람들이 예전에 빨랐던 길로 계속 몰려가는 거랑 비슷해요.

>분산적으로 동작하는 알고리즘은 진짜 까다로워요. 그래서 아직도 개선할 여지가 많다고 보는 사람들이 많대요.
{:.check}

---

### 4-4. Link state vs distance vector

| | Link state (LS) | Distance vector (DV) |
| --- | --- | --- |
| **message complexity** | 라우터 n개, 메시지 O(n²) | 이웃끼리만 교환, 수렴 시간은 상황마다 다름 |
| **수렴 속도** | O(n²) 알고리즘, O(n²) 메시지, oscillation 가능 | 수렴 시간이 들쭉날쭉, routing loop 가능, count-to-infinity |
| **robustness** | 라우터가 틀린 link cost를 알려도 각자 자기 표만 계산 → 피해가 덜 퍼짐 | "나 어디든 엄청 싸게 가!" 같은 틀린 path cost를 알리면 남들이 그 DV를 그대로 써서 에러가 네트워크 전체로 퍼짐 (black-holing) |

DV는 이론적으로는 특정 상황에서 얼마 만에 수렴하는지 증명할 수 있지만, 실무에서는 <mark class="mint">수렴 시간을 통제하기 어렵고</mark>, count-to-infinity까지 생기면 상황이 매우 나빠질 수 있어요.<br>
라우터가 고장 나거나 해킹당했을 때(robustness)도 분석돼 있는데, 관심 있으면 찾아보세요!

---

### 4-5. 문제로 정리하기

이런건 문제로 풀어봐야 머리속에 박히겠죠?

{% include quiz-ip-routing.html %}

---

## Part 5. 실제 네트워크 예시 (Real Computer Network Examples)

라우팅을 이론으로만 봤으니까, 라우터가 실제로 어떻게 연결돼 있는지도 한번 볼게요.

### 5-1. 캠퍼스 네트워크

![실제 캠퍼스 네트워크 구조 (UMass 예시)](/assets/img/major/computer-network/2026-12-06-컴퓨터-네트워크-ip-routing/ip-routing-18.png)

미국 매사추세츠 대학교(UMass) 캠퍼스 네트워크 예시예요. 규모가 이 정도래요.

- firewall 4대, **라우터 10대**, **스위치 2000대 이상**
- wireless access point 6000개, 유선 네트워크 잭 3만 개, 무선 기기 5만 5천 대
- 이걸 전부 **약 15명**이 만들고 운영한대요. 와우..

#### ① 건물 단위 Ethernet + 라우터

스위치 여러 대를 이어서 Ethernet 하나를 만들 수 있었죠.<br>
근데 건물 하나 정도는 Ethernet으로 묶어도 괜찮지만, <mark class="mint">캠퍼스 전체를 Ethernet 하나로 통일하는 건 보통 어려워요.</mark><br>
그래서 건물 단위로 스위치를 묶고(building closets), 바깥과 통신할 수 있게 라우터(aggregation router, Agg1~4)를 달아요.

#### ② Core router 이중화와 border router

aggregation router들은 가운데의 **core router**에 붙어요.<br>
core router는 보통 <mark>한 대만 두지 않고 두 대를 둬요.</mark> 하나가 고장 나면 다른 쪽으로 돌아가야 하니까요.<br>
그래서 각 aggregation router가 core 두 대에 다 연결되는 구조로 **이중화**해요.

그 위에 **border router**를 둬서, 안쪽 traffic과 바깥으로 나가는 traffic의 영역을 나눠요.<br>
이게 정답은 아니지만, 일반적인 캠퍼스 네트워크가 대략 이런 모양이에요.

#### ③ 부분마다 다른 프로토콜

| 위치 | 하는 일 | 링크 속도 |
| --- | --- | --- |
| building closets | Ethernet layer-2 switching | 10G & 1G |
| core ↔ agg | **IS-IS** (intra-domain routing) | 40G |
| border ↔ core | **eBGP, iBGP** (inter-domain routing) | 40G & 100G |
| 캠퍼스 밖으로 | | 10G (100G 예정) |

라우터끼리는 우리가 쓰는 Ethernet보다 훨씬 빠른 링크로 이어요. 여러 라우터에서 traffic이 한꺼번에 몰려도 버틸 수 있게요.

#### ④ 스위치 vs 라우터 다시 보기

| | 라우터 | 스위치 |
| --- | --- | --- |
| 계층 | network layer (network-layer 헤더를 봄) | link layer (link-layer 헤더를 봄) |
| 공통점 | 둘 다 store-and-forward, 둘 다 forwarding table이 있음 | |
| 표 만드는 법 | **routing 알고리즘**과 **IP 주소**로 계산 | **flooding, learning**과 **MAC 주소**로 배움 |

---

### 5-2. 데이터센터 네트워크

방금 본 건 일반 대학교 규모예요. 인하대도 IP 주소가 8만 개쯤이었죠.<br>
그럼 AI 데이터센터 같은 곳은 어떨까요?

데이터센터에는 <mark class="mint">서버 수만~수십만 대가 한 지역에 아주 가깝게</mark> 모여 있어요. Amazon 같은 e-business, YouTube나 Apple 같은 콘텐츠 서버, Google 검색 엔진 같은 것들이요.<br>
여러 애플리케이션이 각자 엄청난 수의 사용자를 상대하고, 신뢰성도 지켜야 하고, 부하가 한쪽으로 몰리지 않게 나눠야 해서 훨씬 고도화된 네트워크가 필요해요.

![데이터센터 네트워크: 랙 → TOR → Tier-2 → Tier-1 → border](/assets/img/major/computer-network/2026-12-06-컴퓨터-네트워크-ip-routing/ip-routing-19.png)

- **server rack:** 랙 하나에 서버(blade) 20~40대
- <mark class="pink"><strong>TOR</strong></mark>(Top of Rack) <strong>switch:</strong> 랙마다 위에 한 대씩. 랙 안의 서버끼리 Ethernet으로 이어 줘요(100G~400G).
- **Tier-2 switch:** 아래 TOR 16개 정도를 연결
- **Tier-1 switch:** 아래 Tier-2 16개 정도를 연결
- **border router:** 데이터센터 바깥과 연결

보면 거의 다 **스위치**예요. <mark>내부 통신이 엄청 많다</mark>고 가정하고 설계한 거예요.<br>
Facebook은 이런 식으로 topology를 직접 설계해서 공개하기도 했어요(F16).

- <mark class="pink"><strong>multipath:</strong></mark> 스위치와 랙이 촘촘하게 얽혀 있어서 랙 사이에 경로가 여러 개 생겨요. 그래서 throughput도 늘고, 하나가 고장 나도 다른 길로 갈 수 있어요.
- <mark class="pink"><strong>load balancer:</strong></mark> 바깥에서 들어온 요청을 데이터센터 안의 어느 서버로 보낼지 나눠 주고, 결과를 돌려줘요. 안쪽 구조는 사용자에게 숨겨요. 그래서 <strong>application-layer routing</strong>이라고 불러요. 평소엔 체감 못 하지만, 대규모 웹 서비스를 하려면 이걸 구축하는 것도 큰 일이래요.

>클라우드가 중요하다고 다들 그쪽 취업 얘기를 많이 하잖아요. 근데 이런 데이터센터를 **직접 설계하고 구축하는 네트워크 엔지니어**는 소수지만 대우가 좋은 분야래요. 관심 있으면 네트워크나 시스템 쪽 연구실에 문을 두드려 보는 것도 방법이에요!
{:.tip}

#### ① [Optional] 그 밖의 이야기

여기부터는 대학원 수준 내용이라 이름만 적어 둘게요.

- **protocol innovations:** RDMA over Converged Ethernet(RoCE), ECN을 쓰는 데이터센터용 혼잡 제어(DCTCP, DCQCN), 관련 서비스와 데이터를 같은 랙이나 가까운 랙에 두기
- **Google ORION:** 데이터센터(Jupiter)와 광역망(B4)을 SDN으로 제어해요. routing protocol 없이 SDN이 직접 관리한대요. "프로토콜은 사라지고 있을까?"라는 질문까지 나와요 👀

---

## 요약

드디어 IP routing까지 정리 끝! 👏🏻👏🏻

| 주제 | 핵심 아이디어 |
| --- | --- |
| Forwarding table 채우기 | 수동 / 라우터끼리 교환(routing protocol) / SDN |
| Graph abstraction | 라우터 = node, 링크 = edge, link cost는 관리자가 정함 (1, bandwidth 반비례, available bandwidth 반비례) |
| 분류 | global = link state = Dijkstra, decentralized = distance vector = Bellman-Ford / static vs dynamic |
| 현실의 문제 | scale(수십억 목적지), administrative autonomy(network of networks) |
| AS | 관리 단위로 묶은 라우터들. intra-AS(안) vs inter-AS(사이), 경계는 gateway router. 인하대 = AS9317 |
| Forwarding table | intra-AS + inter-AS가 같이 만든다 |
| intra vs inter | inter-AS는 **policy가 성능보다 우선** |
| 프로토콜 | RIP·EIGRP(DV), OSPF·IS-IS(LS), BGP(inter-AS의 de facto 표준) |
| Dijkstra | D가 가장 작은 node를 N'에 넣고 이웃만 갱신, n번 반복. predecessor로 tree와 forwarding table |
| Dijkstra 복잡도 | 계산 O(n²) (O(n log n) 가능), 메시지 O(n²), cost가 traffic 따라 바뀌면 oscillation |
| Bellman-Ford | D_x(y) = min_v { c(x,v) + D_v(y) }, 최솟값을 만든 이웃이 next hop |
| Distance vector | 이웃에게만 DV 전송, iterative·asynchronous·distributed·self-stopping |
| link cost 변화 | good news travels fast, bad news travels slow (count-to-infinity) |
| 실제 네트워크 | 캠퍼스: 건물 Ethernet + agg + core 이중화 + border / 데이터센터: TOR → Tier-2 → Tier-1 → border, load balancer |

[중요한것!]

1. 라우팅 알고리즘 분류의 **큰 틀**과 **Dijkstra ↔ link state, Bellman-Ford ↔ distance vector** 대응
2. **Dijkstra 표를 손으로 채우기** (D와 p 같이! 같은 값이면 아무거나)
3. predecessor로 **경로와 forwarding table** 만들기
4. **Bellman-Ford equation**으로 다음 값과 next hop 구하기
5. link state는 flooding, distance vector는 **이웃에게만**
6. inter-AS는 **policy**가 들어간다

### 고민점

1. oscillation 예시(node 4개, 1·e·1)는 그림만 보고 끝까지 따라가 보진 못했어요. 시간 날 때 직접 손으로 풀어 볼게요 ㅜㅜ
2. count-to-infinity를 막는 방법(poisoned reverse 같은 것)도 있다는데, 여기서는 안 다뤄서 나중 과제로 남겨둘게요.

### 다음 글에서 계속~

이걸로 IP routing까지 정리했어요!<br>
앞에서 미뤄 둔 DNS 나머지 부분이랑 DHCP도 따로 정리해볼게용

### 참고 자료

- 강의자료: 노희준, CSE3212 컴퓨터네트워크 Week 13. IP Routing, 인하대학교, 2026
- J. F. Kurose, K. W. Ross, Computer Networking: A Top-Down Approach
- Kurose & Ross interactive exercises: http://gaia.cs.umass.edu/kurose_ross/interactive/
- RFC 1723 (RIP), RFC 7868 (EIGRP), RFC 2328 (OSPF)
- [AS9317 INHA UNIVERSITY (IPlocate)](https://www.iplocate.io/AS9317)
- [Facebook F16 data center network topology](https://engineering.fb.com/data-center-engineering/f16-minipack/)
