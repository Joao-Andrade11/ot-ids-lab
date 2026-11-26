# Laboratório de Segurança OT — Detecção de ataque em rede Modbus/TCP

Laboratório que simula uma **estação de bombeamento de água** controlada por um CLP
via Modbus/TCP, com um **IDS (Suricata)** monitorando a rede de controle. Um atacante
na mesma rede sabota o processo até provocar o transbordo do tanque, e o IDS detecta
cada passo.

O objetivo é demonstrar, de ponta a ponta, o trabalho de melhoria de segurança em
ambientes de tecnologia operacional (OT): modelar o processo, segmentar a rede,
detectar o que foge do normal e documentar em relatório técnico.

> ⚠️ **Uso restrito a este laboratório.** As técnicas de ataque só devem ser executadas
> contra o CLP simulado aqui. Nunca contra equipamentos reais.

---

## Demonstração

O ataque sabota o processo e provoca o transbordo do tanque; em paralelo, o IDS detecta
cada passo pela origem e pela função Modbus usada.

**Ataque em quatro etapas** — reconhecimento, mapeamento, sabotagem do intertravamento e
acionamento forçado da bomba:

![Ataque em quatro etapas](docs/img/02-ataque.png)

**Detecção no IDS** — cada etapa gera um alerta, todos da origem não autorizada
`172.28.0.66` para o CLP `172.28.0.20`:

![Alertas do IDS](docs/img/04-alertas-ids.png)

---

## Arquitetura (IEC 62443)

A rede foi desenhada como uma **zona de controle** isolada. Numa planta real, só a IHM
autorizada conversa com o CLP; essa premissa vira a base da detecção.

```
                 Zona de Controle (172.28.0.0/24)
   ┌───────────────────────────────────────────────────────────┐
   │                                                             │
   │   ┌──────────────┐   Modbus/TCP 502    ┌───────────────┐   │
   │   │  IHM / SCADA  │ ──────legítimo────► │   CLP (PLC)   │   │
   │   │  172.28.0.30  │   (só leitura)      │  172.28.0.20  │   │
   │   └──────────────┘                      └───────────────┘   │
   │                                                  ▲          │
   │   ┌──────────────┐   Modbus/TCP 502              │          │
   │   │   ATACANTE    │ ───────escrita não───────────┘          │
   │   │  172.28.0.66  │        autorizada                       │
   │   └──────────────┘                                          │
   │                                                             │
   │        ┌──────────────────────────────────────┐            │
   │        │  IDS Suricata (172.28.0.10)           │            │
   │        │  escuta toda a rede de controle       │            │
   │        └──────────────────────────────────────┘            │
   └───────────────────────────────────────────────────────────┘
```

| Componente | IP | Papel |
|---|---|---|
| CLP (`plc`) | 172.28.0.20 | Simula a estação de bombeamento e expõe Modbus/TCP na porta 502 |
| IHM (`hmi`) | 172.28.0.30 | Operação legítima, **somente leitura** — define a linha de base |
| Atacante (`attacker`) | 172.28.0.66 | Máquina não autorizada que sabota o processo |
| IDS (`ids`) | 172.28.0.10 | Suricata com regras Modbus, gera os alertas |

---

## O processo simulado

O CLP controla um tanque com bomba de enchimento e um intertravamento de segurança:

- **HR0** nível do tanque (%) — atualizado pelo processo
- **HR1** setpoint de nível (%) — padrão 70
- **HR2** limite de alarme alto (%) — intertravamento, padrão 90
- **HR3** alarme ativo (0/1)
- **C0** bomba · **C1** válvula de saída · **C2** modo manual

A lógica é: a bomba liga abaixo do setpoint e desliga ao atingi-lo; acima do limite de
alarme, o intertravamento desliga a bomba. É esse intertravamento que o ataque neutraliza.

---

## Pré-requisitos

- Docker e Docker Compose
- (opcional, para teste offline) Suricata e tcpdump instalados no host

---

## Passo a passo

### 1. Subir o laboratório

```bash
docker compose up -d --build
```

Sobe CLP, IHM e IDS. Confira o processo rodando normal:

```bash
docker compose logs -f plc
# nivel=68% setpoint=70% alarme_lim=90% bomba=ON manual=0
```

O processo saudável mantém o nível em torno do setpoint de 70%, com a bomba ligando e
desligando sozinha:

![Processo normal](docs/img/01-processo-normal.png)

### 2. Ver o tráfego legítimo da IHM

```bash
docker compose logs -f hmi
# [IHM] nivel=70% setpoint=70% limite=90% alarme=0 bomba=ON
```

Nesse momento o IDS só registra leituras vindas da IHM autorizada — nada suspeito.

### 3. Executar o ataque

```bash
docker compose run --rm attacker
```

O atacante percorre quatro etapas, cada uma pensada para gerar um alerta:

1. **Reconhecimento** — lê a identificação do dispositivo (função 43)
2. **Mapeamento** — lê registradores e coils (função 3/1)
3. **Sabotagem** — setpoint em 100% e limite de alarme em 120%, o que **neutraliza o
   intertravamento** (função 6)
4. **Transbordo** — força o modo manual e liga a bomba (função 5)

No log do CLP você vê o resultado físico do ataque:

```bash
docker compose logs plc | tail
# [PLC] TRANSBORDO DO TANQUE! nivel=108% ...
```

![Transbordo do tanque](docs/img/03-transbordo.png)

### 4. Ver os alertas do IDS

```bash
cat logs/fast.log
```

Saída real deste laboratório (ver `logs/exemplo-alertas.log`):

```
OT MODBUS - Reconhecimento (func 43)                     172.28.0.66 -> 172.28.0.20
OT MODBUS - Leitura do mapa (func 3)                     172.28.0.66 -> 172.28.0.20
OT MODBUS - Escrita NAO autorizada em registrador (func 6)  172.28.0.66 -> 172.28.0.20
OT MODBUS - Escrita NAO autorizada em registrador (func 6)  172.28.0.66 -> 172.28.0.20
OT MODBUS - Escrita NAO autorizada em coil (func 5)      172.28.0.66 -> 172.28.0.20
OT MODBUS - Escrita NAO autorizada em coil (func 5)      172.28.0.66 -> 172.28.0.20
```

A saída estruturada (para SIEM) fica em `logs/eve.json`.

### 5. Encerrar

```bash
docker compose down
```

---

## A lógica das regras (resumo)

A detecção não depende de assinatura de malware; depende de **política**. Em OT o tráfego
é previsível, então a regra de ouro é:

> *Só a IHM autorizada escreve no CLP. Qualquer escrita de outra origem é incidente.*

As regras (`suricata/modbus.rules`) cobrem:

- **reconhecimento** — leitura de identificação do dispositivo (func 43);
- **origem não autorizada** — qualquer Modbus com o CLP que não venha da IHM;
- **escrita não autorizada** — funções 5, 6, 15 e 16 vindas de qualquer IP ≠ IHM;
- **trilha de auditoria** — toda escrita, mesmo legítima, é registrada (evidência para
  ISO/IEC 27001).

---

## Teste offline (sem Docker)

Para validar as regras sobre uma captura, sem subir a stack:

```bash
# 1. rode o CLP localmente
PLC_BIND=127.0.0.1 PLC_PORT=5020 python plc/plc_sim.py &

# 2. capture e ataque
tcpdump -i lo -w ot.pcap port 5020 &
PLC_HOST=127.0.0.1 PLC_PORT=5020 python attacker/attack.py

# 3. rode o Suricata sobre a captura
#    -k none ignora o checksum do loopback (senão os pacotes são descartados)
suricata -k none -c suricata/suricata.yaml -r ot.pcap -l logs/
```

---

## Mapa para a IEC 62443 / ISO 27001

| Prática demonstrada | Referência |
|---|---|
| Segmentação em zonas e conduítes | IEC 62443-3-3 (SR 5.1) |
| Controle de acesso por origem (só a IHM escreve) | IEC 62443-3-3 (SR 1.x) |
| Monitoramento e detecção de intrusão | IEC 62443-3-3 (SR 6.2) |
| Registro de eventos para auditoria | ISO/IEC 27001 A.8.15 (logging) |

O mapeamento detalhado dos controles do Anexo A da ISO/IEC 27001:2022, com a evidência de
cada um, está em [`docs/controles-iso27001.md`](docs/controles-iso27001.md).

---

## Estrutura

```
ot-lab-modbus/
├── docker-compose.yml        # topologia da rede de controle
├── plc/                      # CLP simulado (Modbus/TCP)
├── hmi/                      # IHM legítima (só leitura)
├── attacker/                 # ataque em 4 etapas
├── suricata/                 # suricata.yaml + modbus.rules
├── logs/                     # alertas gerados (fast.log, eve.json)
├── docs/                     # relatório técnico + mapa de controles ISO 27001
├── LICENSE                   # MIT
└── .gitignore
```

---

*Autor: João Pedro de Andrade — projeto de estudo em segurança de OT.*
