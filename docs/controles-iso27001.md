# Controles ISO/IEC 27001:2022 aplicados ao laboratório

Este documento mapeia os controles do **Anexo A da ISO/IEC 27001:2022** que o
laboratório demonstra na prática, com a evidência correspondente. O objetivo é mostrar
como um cenário técnico de OT se traduz em linguagem de governança e auditoria — o
mesmo raciocínio usado numa avaliação de conformidade.

> Escopo: ambiente de laboratório (estação de bombeamento simulada, rede de controle
> 172.28.0.0/24). Mapeamento ilustrativo, para fins de estudo.

---

## Declaração de aplicabilidade (resumo)

| Controle (Anexo A 2022) | Nome | Aplicação no laboratório | Evidência |
|---|---|---|---|
| **A.5.7** | Inteligência de ameaças | A fase de reconhecimento do atacante (leitura de identificação do dispositivo) é reconhecida como tática conhecida e detectada | Regra SID 1000001; alerta de reconhecimento em `logs/fast.log` |
| **A.5.15** | Controle de acesso | Política de que somente a IHM autorizada (172.28.0.30) pode escrever no CLP; qualquer outra origem é negada por padrão | `suricata/modbus.rules` (regras `!$HMI`) |
| **A.5.25** | Avaliação e decisão sobre eventos de SI | Cada alerta do IDS classifica o evento (recon, violação de política, tentativa de comando) e sua severidade | Campo `classtype` e `Priority` nos alertas |
| **A.5.26** | Resposta a incidentes de SI | O alerta de escrita não autorizada é o gatilho de resposta; o relatório define a ação corretiva | `docs/Relatorio-Seguranca-OT.pdf`, seção 6 |
| **A.8.8** | Gestão de vulnerabilidades técnicas | A vulnerabilidade raiz (Modbus sem autenticação) é identificada e tratada por controles compensatórios | `docs/Relatorio-Seguranca-OT.pdf`, seções 3 e 5 |
| **A.8.9** | Gestão de configuração | Topologia, IPs e regras versionados em arquivos de configuração reproduzíveis | `docker-compose.yml`, `suricata/suricata.yaml` |
| **A.8.15** | Registro de logs (logging) | Toda escrita no CLP, inclusive a legítima da IHM, é registrada para trilha de auditoria | Regra SID 1000007; `logs/eve.json` |
| **A.8.16** | Atividades de monitoramento | O IDS monitora continuamente a rede de controle e gera alertas em tempo real | Serviço `ids` (Suricata) no `docker-compose.yml` |
| **A.8.20** | Segurança de redes | A rede de controle é tratada como zona protegida, com tráfego conhecido e monitorado | Rede `control_net` isolada |
| **A.8.22** | Segregação de redes | A zona de controle é segmentada (conceito de zonas e conduítes), separando ativos industriais | `docker-compose.yml` (sub-rede dedicada) |

---

## Como cada controle é demonstrado

### A.5.15 — Controle de acesso
O controle central do laboratório. Em vez de confiar no protocolo (Modbus não autentica),
a política define **quem pode fazer o quê**: a IHM lê e escreve; qualquer outro nó que
escreva no CLP viola a política e gera incidente. É a aplicação do princípio de menor
privilégio em nível de rede industrial.

### A.8.15 e A.8.16 — Logging e monitoramento
São controles irmãos. O **A.8.16** exige detectar; o **A.8.15** exige registrar. O IDS
cobre os dois: gera alerta em tempo real (`fast.log`) e mantém o registro estruturado
(`eve.json`) que serve de evidência auditável. Note que até a escrita legítima da IHM é
registrada — numa auditoria, "não houve alteração" precisa ser **provado**, não presumido.

### A.8.20 e A.8.22 — Segurança e segregação de redes
A rede de controle é uma zona isolada. Numa planta real, esse é o primeiro controle a ser
avaliado: se a rede OT não está segregada da TI corporativa, todos os demais controles
ficam frágeis. O laboratório materializa a zona e o monitoramento do que entra nela.

### A.8.8 — Gestão de vulnerabilidades técnicas
A vulnerabilidade (Modbus sem autenticação) não tem correção no protocolo. O tratamento,
portanto, não é "corrigir", e sim **aceitar com controles compensatórios**: segmentação,
restrição de escrita e monitoramento. Reconhecer isso é parte da avaliação de risco.

### A.5.25 e A.5.26 — Gestão de incidentes
O ciclo fecha aqui: o evento é detectado (A.8.16), classificado (A.5.25) e respondido
(A.5.26). Cada alerta carrega tipo e severidade, o que permite priorizar a resposta.

---

## Relação com a avaliação de risco

O laboratório segue o fluxo clássico de gestão de risco da ISO/IEC 27001:

1. **Ativo:** integridade do processo físico (nível do tanque) e o intertravamento de segurança.
2. **Ameaça:** nó não autorizado na rede de controle.
3. **Vulnerabilidade:** Modbus/TCP sem autenticação nem criptografia.
4. **Impacto:** transbordo do tanque — parada, derramamento, dano a equipamento.
5. **Tratamento:** controles compensatórios (A.5.15, A.8.20, A.8.22, A.8.16).
6. **Risco residual:** monitorado via IDS; qualquer escrita não autorizada vira incidente rastreável.

---

*A norma ISO/IEC 27001 não é reproduzida aqui; os controles são referenciados apenas por
código e nome. Para o texto oficial, consulte a norma publicada pela ABNT/ISO.*
