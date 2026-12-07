# Testes do MesaFácil

A suíte foi executada em Python 3.12 com SQLite, por HTTP local e com dados fictícios. Os três testes de integração passaram.

| Teste | Cenários verificados | Resultado |
| --- | --- | --- |
| test_fluxos | Login, reservas, conflitos, capacidade, chegada, espera, alocação, liberação, consultas e persistência | Aprovado |
| test_roles_and_complements | Perfis de acesso, proteção de formulários, edição, cancelamento, desistência, vínculo com a fila, falha simulada e cópia | Aprovado |
| test_concurrency | Duas solicitações simultâneas para a mesma mesa, com uma única ocupação aceita | Aprovado |

Em cinco consultas por tela, com 30 reservas, 20 registros de fila e 10 mesas, os maiores tempos HTTP locais foram 2,0 ms para reservas, 2,1 ms para fila e 1,7 ms para mesas. A medição exclui a renderização pelo navegador.

Em verificação complementar, a reinicialização do servidor e a recuperação de uma cópia em banco separado preservaram a reserva, a fila e a ocupação. A verificação técnica não mede a usabilidade no atendimento real.
