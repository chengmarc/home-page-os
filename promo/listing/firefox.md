# Firefox Add-ons

Firefox reads a package's languages only when the add-on is first created, and this one was created without any, so a new
version changes no words here. `python3 promo/firefox_listing.py` shows what would change in the name, summary,
description and captions, in every language; with `--send` it fills them in.

## Describe Add-on

### Name

`appName` in `packaging/_locales/<language>/messages.json`, each language into its own listing. Firefox takes 50
characters at most, so these languages have a shorter one here:

#### Shorter names

```text
es-ES = Home Page OS: tus marcadores en un escritorio
fr = Home Page OS : vos favoris sur un bureau
pt-BR = Home Page OS: seus favoritos na área de trabalho
de = Home Page OS: Lesezeichen-Desktop im neuen Tab
ru = Home Page OS: рабочий стол для закладок
```

### Add-on URL

homepage-os (addons.mozilla.org/firefox/addon/homepage-os/)

### Summary (250 characters max)

`appDescription` in `packaging/_locales/<language>/messages.json`, each language into its own listing. A new version
doesn't change it here (seen with Koi Pond), so paste it again when it changes.

### Description

[description.md](description.md), each language into its own listing. On 2026-12-29 the public listing had English only.

### Categories

Bookmarks, Tabs

### Email

Leave blank: optional, and anything here is shown publicly.

### Website

https://home.chengmarc.com/

### License

Apache License 2.0

## Images

### Add-on icon (128x128)

```text
packaging/icons/icon-128.png
```

### Screenshots (1280x800)

```text
promo/out/store/en/screenshot-1-en.png
promo/out/store/en/screenshot-2-en.png
promo/out/store/en/screenshot-3-en.png
```

One set for every language: Firefox can't localize the pictures, only their captions.

### Screenshot captions

In the order of the screenshots, in each language.

#### English

```text
Your bookmarks, as a desktop. Every link is an icon, with a menu bar above and a dock below.
In sync with your browser. Say yes once, and the desktop follows your Bookmarks bar.
All Apps. Your folders become categories, and typing a few letters finds any site.
```

#### Español

```text
Tus marcadores, en un escritorio. Cada enlace es un icono; arriba, la barra de menús, y abajo, el Dock.
En sintonía con tu navegador. Acepta una vez y el escritorio seguirá tu barra de marcadores.
Todas las apps. Cada carpeta es una categoría, y basta con teclear unas letras para encontrar un sitio.
```

#### Français

```text
Vos favoris, sur un vrai bureau. Chaque lien est une icône, avec la barre des menus en haut et le Dock en bas.
Toujours synchronisé avec votre navigateur. Acceptez une fois, et le bureau suit votre barre de favoris.
Toutes les apps. Chaque dossier est une catégorie, et quelques lettres suffisent pour trouver un site.
```

#### Português

```text
Seus favoritos em uma mesa de verdade. Cada link é um ícone, com a barra de menus em cima e o Dock embaixo.
Em sincronia com o navegador. Aceite uma vez, e a mesa acompanha sua barra de favoritos.
Todos os apps. Cada pasta é uma categoria, e bastam algumas letras para achar um site.
```

#### Deutsch

```text
Deine Lesezeichen auf einem Schreibtisch. Jeder Link ist ein Symbol, oben die Menüleiste, unten das Dock.
Synchron mit deinem Browser. Einmal zustimmen, und der Schreibtisch folgt deiner Lesezeichenleiste.
Alle Apps. Jeder Ordner ist eine Kategorie, und ein paar Buchstaben genügen, um eine Seite zu finden.
```

#### Русский

```text
Ваши закладки на рабочем столе. Каждая ссылка — значок, сверху строка меню, снизу Dock.
Всегда в курсе ваших закладок. Согласитесь один раз, и рабочий стол будет следовать за панелью закладок.
Все приложения. Каждая папка — категория, а нужный сайт находится по нескольким буквам.
```

#### 简体中文

```text
书签上桌面，一目了然。每个链接都是一个图标，顶部是菜单栏，底部是程序坞。
与浏览器保持同步。只需同意一次，桌面就会跟着书签栏自动更新。
所有应用。一个文件夹就是一个分类，输入几个字就能找到网站。
```

#### 日本語

```text
ブックマークを、デスクトップに。リンクはアイコンになり、上にメニューバー、下に Dock が並びます。
ブラウザといつも同期。一度許可すれば、デスクトップがブックマークバーに合わせて更新されます。
すべてのアプリ。フォルダごとにカテゴリ分けされ、数文字の入力でサイトが見つかります。
```

## Additional Details

### Tags

privacy, search, google, youtube, facebook, reddit, twitter, whatsapp, social media, streaming

### Contribution URL

Leave blank: there is no GitHub Sponsors page.

### Home page

https://home.chengmarc.com/
