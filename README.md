# MesaFácil

**Tech2 · Projeto Extensionista Integrador II UNIVAG-**

João Vitor Cordeiro Juliano e Pedro Henrique Sempio

O MesaFácil reúne reservas, fila de espera e ocupação de mesas do Sagrado Sal em uma aplicação web local. A recepção registra a chegada dos grupos, o salão libera mesas e a gestão acompanha o atendimento.





## Execução local

O sistema usa Python 3.10 ou superior, SQLite e HTML/CSS.

1. Baixe o projeto em **Code → Download ZIP** e extraia a pasta.
2. No Windows, abra **INICIAR.bat**. Outra opção é executar `python app.py` no terminal da pasta do projeto. No Linux e no macOS, use `python3 app.py`.
3. Abra http://127.0.0.1:8000 no navegador. Mantenha o terminal aberto durante o uso. Para encerrar, pressione Ctrl+C.

## Contas fictícias de demonstração

|Perfil|E-mail|Permissões|
|-|-|-|
|Recepção|atendente@mesafacil.local|Reservas, fila, mesas e painel|
|Salão|salao@mesafacil.local|Consulta e liberação de mesas|
|Gestor|gestor@mesafacil.local|Consulta do painel|

Senha exclusiva das contas de demonstração — -------------`MesaFacil123!`<---------------

## Fluxo de atendimento

Com o perfil de recepção, cadastre uma reserva para quatro pessoas em uma mesa livre de quatro lugares. Registre a chegada, escolha **Alocar mesa** e confirme a ocupação. Confira a situação da reserva e o painel. Com o perfil de salão, libere a mesa. Para testar a fila, cadastre um grupo sem reserva e aloque-o em uma mesa livre com capacidade suficiente.

## Testes e persistência

Execute `python -m unittest -v` na pasta do projeto. Os testes utilizam bancos temporários. Os cenários e resultados estão em testemd

O arquivo local `mesafacil.db` é criado automaticamente. Para fazer uma cópia, execute `python backup.py copia.db`. Para restaurá-la em outro arquivo, execute `python backup.py restaurado.db --origem copia.db`. Com o servidor encerrado, preserve o banco antigo e use a variável de ambiente `MESAFACIL\_DB` para apontar para o banco recuperado.

## Escopo

Versão acadêmica local com dez mesas de teste e intervalos de duas horas por reserva. Os perfis são predefinidos. Pedidos, cozinha, pagamentos, estoque, delivery e integrações externas ficam fora do escopo. Utilize apenas dados fictícios. O servidor local não foi preparado para exposição à internet.

