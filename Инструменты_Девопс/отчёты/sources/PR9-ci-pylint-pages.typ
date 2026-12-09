#import "common.typ": *

// Заглушки для материалов, которые появятся после запуска в GitHub.
#let ph(kind, what) = block(
  width: 100%, inset: 8pt, breakable: false,
  stroke: (dash: "dashed", paint: luma(120), thickness: 0.6pt),
  fill: luma(250),
)[#text(size: 10pt)[*[#kind: #what]*]]
#let shot-ph(what) = ph("СКРИНШОТ", what)
#let pic(path, caption) = figure(image(path, width: 100%), caption: caption)

#let listing(path, lang: none, caption: none) = block(
  width: 100%, inset: 6pt, fill: luma(245), stroke: 0.4pt + luma(200),
  breakable: true,
)[#text(font: ("DejaVu Sans Mono", "Liberation Mono"), size: 8.5pt)[#raw(read(path), lang: lang, block: true)]]

#titlepage(
  work-type: "Практическая работа",
  number: 9,
  discipline: discipline,
  topic: "Статический деплой и первый CI. GitHub Pages, GitHub Actions, Pylint",
  group: group,
  student: student,
  teacher-position: teacher-position,
  teacher: teacher,
  year: year,
)

#show: gost.with(profile: "mirea")
#pagebreak()

= Цель и задачи работы
*Цель:* сформировать практические навыки автоматической проверки изменений и
публикации статической документации средствами GitHub Actions и GitHub Pages.

*Задачи:*
+ различить события, задания, шаги и действия в GitHub Actions;
+ настроить запуск Pylint при событиях `push` в `main` и `pull_request` в `main`;
+ подключить проверку к Pull Request и исследовать её поведение при ошибке в коде;
+ собирать сайт из Markdown средствами MkDocs и публиковать его на GitHub Pages через артефакт;
+ применить принцип минимально необходимых прав для `GITHUB_TOKEN`;
+ диагностировать отказ проверки и отказ публикации по журналам и убедиться, что неудачный выпуск не заменяет предыдущую работающую версию сайта.

Репозиторий: #link("https://github.com/Undeadguy0/devops-docs")\
Сайт: #link("https://undeadguy0.github.io/devops-docs/")

= Схема CI/CD
Конвейер состоит из двух независимых контуров (рис. 1).

#figure(
  block(width: 100%, inset: 8pt, stroke: 0.5pt + luma(150))[
    #set text(size: 10pt)
    #grid(
      columns: (1fr, auto, 1fr, auto, 1fr),
      align: horizon + center, gutter: 4pt,
      rect(inset: 6pt)[Pull Request\ в `main`],
      [→],
      rect(inset: 6pt)[CI — code quality\ job `pylint`\ (`contents: read`)],
      [→],
      rect(inset: 6pt)[статус проверки\ `pylint` в PR],
    )
    #v(6pt)
    #grid(
      columns: (1fr, auto, 1fr, auto, 1fr, auto, 1fr),
      align: horizon + center, gutter: 4pt,
      rect(inset: 6pt)[`push` в `main`\ (`docs/**` и др.)],
      [→],
      rect(inset: 6pt)[job `build`\ MkDocs → `site/`\ → артефакт],
      [→],
      rect(inset: 6pt)[job `deploy`\ `needs: build`\ `deploy-pages`],
      [→],
      rect(inset: 6pt)[GitHub Pages\ (окружение\ `github-pages`)],
    )
  ],
  caption: [Контур CI (сверху) ничего не публикует; контур Publish documentation (снизу) запускается только после `push` в `main`.],
)

= Задание 1. Исходная документация и код
Репозиторий `devops-docs` создан публичным, склонирован по SSH. В ветке `main`
созданы каталоги `docs`, `src`, `.github/workflows` и файлы по методичке.

== Структура репозитория после первого коммита
#listing("listings/pr9/tree.txt")
#pic("shots/pr9/02-repo.png", [Публичный репозиторий `devops-docs` на GitHub]) <fig-02>

#pic("shots/pr9/03-git.png", [Удалённый репозиторий и файлы под контролем Git]) <fig-03>

== Ключевые файлы
`.gitignore`:
#listing("listings/pr9/gitignore.txt")
`requirements-dev.txt`:
#listing("listings/pr9/requirements-dev.txt")
`src/status.py`:
#listing("listings/pr9/status.py", lang: "python")
`mkdocs.yml`:
#listing("listings/pr9/mkdocs.yml", lang: "yaml")

Файлы `docs/index.md`, `docs/runbook.md`, `docs/incidents.md` и `README.md`
созданы по тексту методички с подстановкой логина `Undeadguy0` и ФИО автора.

== Почему `site/` в `.gitignore`
Каталог `site/` — производный результат команды `mkdocs build`. Он полностью
воспроизводится из исходников и конфигурации, поэтому хранение его в Git
раздувало бы историю, создавало бы лишние конфликты и могло бы разойтись с
исходниками. Публикуемый сайт собирает workflow на runner.

= Задание 2. CI и инцидент с Pylint
== Первый workflow
`.github/workflows/quality.yml`:
#listing("listings/pr9/quality.yml", lang: "yaml")
`push` отфильтрован по `main`, `pull_request` — по целевой ветке `main`. Права
токена ограничены `contents: read`: публикации и секретов в workflow нет.

#pic("shots/pr9/01-ci-runs.png", [Первый запуск workflow «CI — code quality» по push в `main` завершён успешно]) <fig-01>

#pic("shots/pr9/04-workflow.png", [Файл workflow, использованный в запуске (коммит `8947c16`)]) <fig-04>

#pic("shots/pr9/05-job-pylint.png", [Задание `pylint` первого запуска: установлен Python 3.12.16, все шаги успешны]) <fig-05>

== Инцидент 1: красная проверка в Pull Request
В ветке `fix/status-message` функция приведена к виду с неиспользуемой переменной:
#listing("listings/pr9/status-defect.py", lang: "python")
#pic("shots/pr9/06-pr-red.png", [PR `fix/status-message`: проверка `pylint (pull_request)` неуспешна]) <fig-06>
#pic("shots/pr9/07-w0612-log.png", [Журнал шага Static analysis: `src/status.py:6:4: W0612`, код возврата 4]) <fig-07>

Для проверки автор воспроизвёл дефект локально той же версией Pylint 4.1.3.
Вывод локального запуска (не журнал GitHub Actions):
#listing("listings/pr9/pylint-local.txt")

*Разбор.* Файл `src/status.py`, строка 6, код `W0612` (`unused-variable`): в
функции объявлена локальная переменная `details`, значение которой нигде не
используется. Pylint нашёл сообщение включённой категории и завершился
ненулевым кодом; ненулевой код делает шаг `Static analysis` неуспешным, шаг —
задание `pylint` неуспешным, а неуспешное задание — красной
проверкой в PR. Параметр `continue-on-error: true` превратил бы эту ошибку в
ложно успешную проверку, то есть скрыл бы дефект, а не исправил его.

Исправление: строка `details = "temporary"` удалена, правило Pylint не
отключалось; исправление отправлено в ту же ветку вторым коммитом.

#pic("shots/pr9/08-pr-green.png", [Тот же PR после исправления: проверка `pylint` успешна, конфликтов нет]) <fig-08>

#pic("shots/pr9/09-job-green.png", [Повторный запуск `pylint` для исправленной ветки: шаг Static analysis без сообщений]) <fig-09>

#pic("shots/pr9/10-merged.png", [PR \#1 слит в `main` (коммит `13736f7`), ветка `fix/status-message` удалена]) <fig-10>
#pic("shots/pr9/11-push-run.png", [Отдельный запуск CI по событию push в `main` после merge: Success]) <fig-11>

*Почему второй `git push` запустил проверку повторно без нового PR.* PR — это
связь между исходной и целевой веткой. Новый коммит в исходной ветке изменяет
головной коммит PR, GitHub формирует событие `pull_request` типа `synchronize`,
и workflow запускается для нового состояния, поэтому открывать второй PR не нужно.

= Задание 3. Публикация Pages и инцидент с правами
== Источник публикации
В Settings → Pages → Build and deployment → Source выбран *GitHub Actions*;
ветка `main` и каталог `/docs` источником не заданы.

#pic("shots/pr9/12-pages-source.png", [Settings → Pages: источник публикации GitHub Actions]) <fig-12>

== Первая версия `pages.yml` (намеренно без `id-token: write`)
Workflow добавлен через PR из ветки `ci/publish-docs`.
#listing("listings/pr9/pages-v1.yml", lang: "yaml")

В PR выполнился только `pylint`: у `pages.yml` нет триггера `pull_request`.
После merge изменился `pages.yml`, что соответствует фильтру `paths`, и началась
публикация.

#pic("shots/pr9/13-pages-fail.png", [Запуск Publish documentation после merge PR \#2: `build` успешен, `deploy` завершился ошибкой]) <fig-13>

Запуск: #link("https://github.com/Undeadguy0/devops-docs/actions/runs/48262606383")

#pic("shots/pr9/14-deploy-log.png", [Журнал шага Deploy to GitHub Pages: `Unable to get ACTIONS_ID_TOKEN_REQUEST_URL` и `Ensure GITHUB_TOKEN has permission "id-token: write"`]) <fig-14>

Ссылка на PR `ci/publish-docs`: #link("https://github.com/Undeadguy0/devops-docs/pull/2")

== Исправление прав
В ветке `fix/pages-permissions` блок `permissions` приведён к виду:
```yaml
permissions:
  contents: read
  pages: write
  id-token: write
```
Комментарий «ИНЦИДЕНТ 2» удалён. Итоговый workflow:
#listing("listings/pr9/pages-v2.yml", lang: "yaml")
Ссылка на PR `fix/pages-permissions`: #link("https://github.com/Undeadguy0/devops-docs/pull/3")

#pic("shots/pr9/15-pages-ok.png", [Запуск Publish documentation после merge PR \#3: `build` и `deploy` успешны]) <fig-15>

#pic("shots/pr9/16-env-url.png", [Задание `deploy`: URL окружения `github-pages` — https://undeadguy0.github.io/devops-docs/]) <fig-16>
#pic("shots/pr9/17-home-v1.png", [Главная страница опубликованного сайта с отметкой «Версия: 1»]) <fig-17>
#pic("shots/pr9/18-runbook.png", [Опубликованная страница «Эксплуатация»]) <fig-18>

#pic("shots/pr9/19-incidents.png", [Опубликованная страница «Журнал типовых инцидентов»]) <fig-19>
#pic("shots/pr9/20-build-log.png", [Журнал задания `build`: `mkdocs build --strict --site-dir site` собирает сайт в каталог `site`, шаг Upload Pages artifact упаковывает его в артефакт `github-pages` (862647 байт)]) <fig-20>

== Ответы на вопросы шагов 3.4 и 3.7
*Шаг 3.4.*
+ Успех `build` означает только то, что сайт собран, а артефакт загружен. Публикация выполняется отдельным заданием `deploy`, которому нужны права на API Pages и OIDC-токен; их отсутствие обнаруживается лишь там.
+ `pages: write` даёт право обращаться к API Pages, но `deploy-pages` перед публикацией запрашивает OIDC-токен; без `id-token: write` переменные для его получения на runner не создаются, и шаг падает до обращения к Pages. `contents: write` не нужен, потому что публикация идёт через артефакт и ничего не записывается в репозиторий.
+ Персональный токен избыточен: он имеет более широкие права, живёт дольше, хранится как секрет и при утечке даёт доступ вне этого репозитория. `GITHUB_TOKEN` создаётся на один запуск и ограничен блоком `permissions`, поэтому исправление прав точнее и безопаснее.

*Шаг 3.7.* `docs/index.md` — исходник в Markdown; браузер не умеет отображать его как готовую страницу. MkDocs преобразует его в `site/index.html` (HTML с темой, навигацией и стилями), и именно содержимое `site/` упаковывается в артефакт и публикуется.

= Задание 4. Неудачный выпуск документации и восстановление
== Инцидент 3: битая ссылка прошла CI
В ветке `docs/add-recovery-link` маркер на главной заменён на «Версия: 2», а в
конец `docs/runbook.md` добавлена ссылка на несуществующий файл:
#listing("listings/pr9/runbook-broken.md")
Файл `docs/recovery.md` не создавался.

В PR проверка `pylint` прошла успешно, и PR был слит.

Зелёный `pylint` не свидетельствует о корректности документации: CI проверяет
только Python-код `src/status.py` и не собирает сайт. Битая ссылка находится в
Markdown и обнаруживается только `mkdocs build --strict`.

Локальная проверка той же версии MkDocs 1.6.1 (не журнал GitHub Actions):
#listing("listings/pr9/mkdocs-local-broken.txt")

#pic("shots/pr9/22-docs-fail.png", [Запуск Publish documentation после merge PR \#4: шаг Build documentation завершился ошибкой, `deploy` пропущен]) <fig-22>

Запуск: #link("https://github.com/Undeadguy0/devops-docs/actions/runs/48265292297")\
Ссылка на PR `docs/add-recovery-link`: #link("https://github.com/Undeadguy0/devops-docs/pull/4")
#pic("shots/pr9/23-home-still-v1.png", [Сайт после неудачной сборки: на главной по-прежнему «Версия: 1»]) <fig-23>

*Разбор инцидента.*
- *Симптом:* failed workflow Publish documentation после merge.
- *Затронутый компонент:* сборка MkDocs, задание `build`.
- *Доказательство:* `WARNING - Doc file 'runbook.md' contains a link 'recovery.md', but the target is not found among documentation files.` и `Aborted with 1 warnings in strict mode!`, код возврата 1.
- *Причина:* ссылка указывает на несуществующий файл; `--strict` превращает предупреждение в ошибку.
- *Влияние:* новая версия не опубликована, предыдущая версия сайта остаётся доступной.

== Восстановление
В ветке `docs/fix-recovery-link` ссылка заменена на существующий файл:
`Перед восстановлением изучите [журнал типовых инцидентов](incidents.md).`

#pic("shots/pr9/24-fix-deploy.png", [Запуск Publish documentation после merge PR \#5 (`docs/fix-recovery-link`): `build` и `deploy` успешны, артефакт `github-pages` 843 КБ]) <fig-24>

Ссылка на PR `docs/fix-recovery-link`: #link("https://github.com/Undeadguy0/devops-docs/pull/5")
#pic("shots/pr9/25-home-v2.png", [Главная страница после восстановления: «Версия: 2»]) <fig-25>

#pic("shots/pr9/26-incidents-link.png", [Страница «Журнал типовых инцидентов», открытая по исправленной ссылке]) <fig-26>

= Самостоятельная работа. Проверка документации в Pull Request
В `quality.yml` после шага Static analysis добавлен шаг (название job `pylint`
не менялось):
```yaml
      - name: Validate documentation
        run: mkdocs build --strict --site-dir /tmp/docs-site
```
Итоговый `quality.yml` (ветка `ci/validate-docs`):
#listing("listings/pr9/quality-final.yml", lang: "yaml")

#pic("shots/pr9/27-validate-green.png", [PR \#6 `ci/validate-docs`: проверка успешна в PR и после merge в `main`]) <fig-27>
#pic("shots/pr9/28-control-red.png", [Контрольный PR \#7: шаг Validate documentation отклоняет ссылку на `missing-page.md` до merge]) <fig-28>
#pic("shots/pr9/29-control-green.png", [Тот же PR после удаления ссылки: проверка успешна, слияние разрешено]) <fig-29>

#figure(
  table(
    columns: (auto, 1fr, 1fr),
    align: left,
    [*Место проверки*], [*Когда узнаём о дефекте*], [*Меняется ли опубликованный сайт*],
    [Только `pages.yml` после merge], [После попадания дефекта в `main`], [Нет, если отказ произошёл до `deploy`],
    [`quality.yml` в PR и после merge], [До слияния], [Нет; дефектный PR не должен быть принят],
  ),
  caption: [Сравнение расположений проверки сборки документации],
)

Триггер `pull_request` в `pages.yml` не нужен: проверка в PR — это только
сборка во временный каталог, её уже выполняет `quality.yml`. Публикация должна
происходить только после merge в `main`, иначе любой нерассмотренный PR мог бы
заменить общедоступный сайт.

= Условия, проверяемые перед сдачей
#table(
  columns: (auto, 1fr, 1fr),
  align: left,
  [*№*], [*Условие*], [*Подтверждение*],
  [1], [CI запускается для push в `main` и PR в `main`], [@fig-11, @fig-08],
  [2], [Pylint имеет только `contents: read`], [`quality.yml`],
  [3], [W0612 воспроизведён и исправлен без отключения проверки], [@fig-06, @fig-07, @fig-08],
  [4], [Pages использует источник GitHub Actions], [@fig-12],
  [5], [Отказ deploy из-за прав и минимальное исправление], [@fig-14; блок `permissions`],
  [6], [Сайт собран из `site/` и опубликован], [@fig-15, @fig-16, @fig-20],
  [7], [Отказ MkDocs после merge, прежняя версия сохранилась], [@fig-22, @fig-23],
  [8], [Исправление ссылки опубликовало версию 2], [@fig-24, @fig-25],
  [9], [Сборка документации перенесена в CI для PR], [@fig-28, @fig-29],
  [10], [В Git нет `site/`, `.env`, ключей и токенов], [@fig-30],
)

#pic("shots/pr9/30-git-final.png", [Итоговое состояние: рабочий каталог чист, в Git нет `site/`, `.env`, ключей и токенов]) <fig-30>

= Ответы на контрольные вопросы
+ *Workflow, job, step, action.* Workflow — YAML-файл в `.github/workflows/` с описанием всего процесса. Job — независимая единица выполнения на runner. Step — отдельная команда `run` или готовое действие `uses` внутри job. Action — готовый переиспользуемый модуль, вызываемый шагом (`actions/checkout`). Отдельный runner получает каждый job; шаги одного job выполняются на одном runner.
+ *Почему CI на push и pull_request, а Pages — только на push в main.* CI должен проверять изменение до слияния (PR) и результат после слияния (push). Публикация должна происходить только из проверенного `main`, иначе любой PR мог бы заменить общедоступный сайт.
+ *`branches: [main]` в `pull_request`.* Указывает на целевую (базовую) ветку PR, а не на исходную.
+ *Код возврата Pylint.* Ненулевой код делает шаг неуспешным, неуспешный шаг по умолчанию завершает job ошибкой, а job с ошибкой делает проверку в PR красной. `continue-on-error` несовместим с назначением проверки, так как превращает ошибку в ложный успех.
+ *Второй push обновляет PR.* Новый коммит в исходной ветке меняет головной коммит PR; GitHub создаёт событие `pull_request` (`synchronize`) и запускает проверки заново.
+ *Зелёный Pylint и ссылки MkDocs.* Pylint анализирует только Python-код и не собирает документацию. Обнаружение переносится на этап PR добавлением шага `mkdocs build --strict` в `quality.yml`.
+ *configure-pages, upload-pages-artifact, deploy-pages.* `configure-pages` получает настройки Pages; `upload-pages-artifact` упаковывает каталог сайта в артефакт; `deploy-pages` публикует артефакт в окружение `github-pages`. `needs: build` гарантирует, что публикация начнётся только после успешной сборки и загрузки артефакта.
+ *`pages: write` и `id-token: write`.* `pages: write` нужен для работы с API Pages; `id-token: write` — для получения OIDC-токена, подтверждающего публикацию. Одного `pages: write` недостаточно, потому что без `id-token: write` токен не создаётся и шаг падает ещё до обращения к Pages. `contents: write` не нужен: публикация идёт через артефакт, в репозиторий ничего не записывается.
+ *`GITHUB_TOKEN` и персональный токен.* `GITHUB_TOKEN` создаётся автоматически на один запуск и ограничивается блоком `permissions`. Персональный токен создаёт человек, он действует долго, хранится как секрет и обычно имеет более широкие права; в этой работе он не нужен.
+ *Артефакт — каталог `site/`.* Именно в нём лежит собранный сайт, и `index.html` должен быть на верхнем уровне артефакта. Корень репозитория или `docs/` содержат исходники Markdown и служебные файлы, которые браузер не отображает как готовый сайт.
+ *Почему прежний сайт остался.* Отказ произошёл на шаге сборки, до задания `deploy`, поэтому публикация не начиналась. Если бы отказ случился после частичного применения новой публикации, ответ мог бы быть другим: failed deployment не равнозначен автоматическому откату, и состояние сайта пришлось бы проверять отдельно.
+ *`concurrency` и `cancel-in-progress: false`.* Группа `pages` упорядочивает публикации и не допускает одновременных деплоев. `cancel-in-progress: false` не обрывает уже начавшийся деплой; ожидается актуальный следующий запуск.
+ *Re-run jobs.* Повторный запуск использует тот же коммит и ту же версию workflow, поэтому воспроизводит ту же ошибку. Какой коммит использует запуск, видно на странице запуска (SHA коммита) и в журнале шага Checkout.
+ *`.env` и серверная документация в публичном репозитории.* Публичные данные сразу могут быть скопированы; удаление отдельным коммитом не убирает их из истории Git, форков и кэшей, поэтому утёкший секрет считается скомпрометированным.
+ *Артефакт и кэш.* Артефакт — результат сборки, передаваемый между заданиями или публикуемый; кэш только ускоряет повторную установку зависимостей и не гарантирует результат. Заданию `deploy` необходим артефакт.
+ *Закрепление actions на SHA.* Тег (например, `v7`) — перемещаемая ссылка: автор или злоумышленник при компрометации может переназначить его на другой код. Полный SHA коммита неизменяем, поэтому закрепление защищает от подмены; в учебной работе для простоты использованы основные версии тегов.
+ *Почему прямой push в main может отклоняться.* Если для `main` включено правило, требующее успешной проверки `pylint`, то у нового коммита при прямом push такой проверки ещё нет, и GitHub отклоняет обновление ветки (GH013). Поэтому изменения, в том числе исправления workflow, вносятся через отдельную ветку и PR, где проверка выполняется до слияния.

= Выводы
В рамках работы подготовлены два workflow (`quality.yml` и `pages.yml`), документация MkDocs и учебный код для Pylint; описаны три инцидента с разбором по пяти элементам (симптом, доказательство, причина, исправление, проверка восстановления) и самостоятельное задание по переносу проверки документации в PR.

Результаты подтверждены фактическими запусками в репозитории `Undeadguy0/devops-docs`. Проверка Pylint выполняется и для PR, и после merge в `main`: дефект W0612 дал красную проверку в PR \#1 и был исправлен вторым коммитом без отключения правила. Первая публикация упала на задании `deploy` из-за отсутствия права `id-token: write`; после его добавления (PR \#3) сайт опубликован по адресу https://undeadguy0.github.io/devops-docs/ с отметкой «Версия: 1». Битая ссылка на `recovery.md` прошла зелёный Pylint, но остановила сборку MkDocs, и сайт сохранил версию 1; после исправления ссылки (PR \#5) опубликована версия 2. Перенос `mkdocs build --strict` в `quality.yml` (PR \#6) позволил обнаружить контрольную битую ссылку в PR \#7 до слияния. В репозитории нет каталога `site/`, файлов `.env`, ключей и токенов.
