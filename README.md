# MesaFácil

Desenvolvemos o MesaFácil para ajudar a equipe do Sagrado Sal a organizar as reservas e a fila de espera. Quando um grupo vai embora, o pessoal do salão libera a mesa pelo sistema. A recepção pode então consultar a disponibilidade e chamar o próximo grupo.

Nesta primeira versão, focamos no atendimento desde a chegada do cliente até a liberação da mesa. Pedidos, cozinha e pagamentos ficaram fora do projeto.

[Veja o MesaFácil funcionando no YouTube (1min52s)](https://youtu.be/J0zQfNiAF90)

## Como rodar no seu computador

Você só precisa ter o **Python 3.10 ou mais recente** instalado. Usamos HTML e CSS nas telas e SQLite para guardar os dados. Tudo roda no próprio computador, sem precisar instalar outras bibliotecas ou configurar um banco de dados.

1. Aqui no GitHub, clique em **Code → Download ZIP** e extraia o arquivo.
2. Abra a pasta que contém o arquivo `app.py`.
3. No Windows, dê dois cliques em `INICIAR.bat`. Se preferir usar o terminal, execute `python app.py`. No Linux ou macOS, use `python3 app.py`.
4. Se o navegador não abrir sozinho, acesse [http://127.0.0.1:8000](http://127.0.0.1:8000).

Deixe o terminal aberto enquanto estiver usando o sistema. Para encerrar, pressione `Ctrl+C` no terminal.

## Qual conta usar?

Para conhecer o sistema, comece pela **Recepção**. É o perfil que dá acesso a todas as telas. A senha das três contas de demonstração é `MesaFacil123!`.

| Perfil | E-mail | O que dá para fazer |
| --- | --- | --- |
| Recepção | `atendente@mesafacil.local` | Gerenciar reservas, organizar a fila, ocupar e liberar mesas e consultar o painel |
| Salão | `salao@mesafacil.local` | Consultar e liberar mesas |
| Gestor | `gestor@mesafacil.local` | Acompanhar o atendimento pelo painel, sem alterar os registros |

## Um exemplo de atendimento

Com a conta da recepção, faça uma reserva para quatro pessoas na mesa 02. Escolha um horário disponível para hoje. Na lista de reservas, clique em **Registrar chegada** e depois em **Alocar mesa**. Confirme a ocupação e volte à tela de reservas.

Você vai ver que a reserva aparece como **Atendida**, mas a mesa continua **Ocupada**. Isso acontece porque o grupo já foi recebido e ainda está no restaurante. Quando o grupo sair, entre com a conta do salão e clique em **Liberar** na linha da mesa 02.

Para experimentar a fila de espera, cadastre um grupo sem reserva na tela **Fila de espera**. Assim que o grupo ocupar uma mesa, ele sai da fila automaticamente.

**Por que não consigo ocupar uma mesa livre?** O sistema considera duas horas por atendimento. Se uma mesa estiver reservada para as 20h, por exemplo, ela não poderá receber outro grupo às 19h.

## Testes

Para rodar os testes, abra o terminal na pasta do projeto e execute `python -m unittest -v`. No Linux ou macOS, use `python3 -m unittest -v`.

Os testes usam bancos temporários e preservam as reservas cadastradas durante a demonstração. Registramos os cenários e os resultados em [TESTES.md](TESTES.md).

## Onde ficam os dados?

Na primeira execução, o sistema cria o arquivo `mesafacil.db` na pasta do projeto. É por isso que as reservas continuam lá quando você fecha e abre o MesaFácil.

<details>
<summary>Como fazer e recuperar um backup</summary>

Para criar uma cópia do banco, execute `python backup.py copia.db`. Para recuperar os dados em um arquivo separado, use `python backup.py restaurado.db --origem copia.db`. Para abrir a cópia recuperada, encerre o servidor, defina a variável de ambiente `MESAFACIL_DB` com o caminho de `restaurado.db` e inicie o sistema novamente.

</details>

Preparamos esta versão para demonstração local, com dez mesas e contas de acesso predefinidas. Use apenas dados autorizados e mantenha o servidor fora da internet.

## Equipe Tech2

João Vitor Cordeiro Juliano e Pedro Henrique Sempio  
Projeto Extensionista Integrador II — UNIVAG, 2026/2
