/** @odoo-module **/

import publicWidget from "@web/legacy/js/public/public_widget";
import { rpc } from "@web/core/network/rpc";
import { _t } from "@web/core/l10n/translation";
import { debounce } from "@web/core/utils/timing";

const DEFAULT_BOOK_CODE = "GEN";
const DEFAULT_CHAPTER = 1;
const SEARCH_DEBOUNCE = 350;
const MIN_SEARCH_LENGTH = 3;

const BibleReader = publicWidget.Widget.extend({
    selector: ".s_rhema_bible",
    // The reader must stay inert in the builder: what it injects would end up in
    // the saved page arch, freezing today's book list and verses into the page.
    disabledInEditableMode: true,
    events: {
        "click .o_rhema_bible_book_menu .o_rhema_bible_option": "_onBookSelected",
        "click .o_rhema_bible_chapter_menu .o_rhema_bible_option": "_onChapterSelected",
        "click .o_rhema_bible_verse_menu .o_rhema_bible_option": "_onVerseSelected",
        "click .o_rhema_bible_result": "_onResultSelected",
        "input .o_rhema_bible_search_input": "_onSearchInput",
    },

    /**
     * @override
     */
    async start() {
        this.books = [];
        this.currentBook = null;
        this.currentChapter = null;
        this.currentVerse = null;
        this.bookMenuEl = this.el.querySelector(".o_rhema_bible_book_menu");
        this.chapterMenuEl = this.el.querySelector(".o_rhema_bible_chapter_menu");
        this.verseMenuEl = this.el.querySelector(".o_rhema_bible_verse_menu");
        this.versesEl = this.el.querySelector(".o_rhema_bible_verses");
        this.titleEl = this.el.querySelector(".o_rhema_bible_reader_title");
        this.versionEl = this.el.querySelector(".o_rhema_bible_version_name");
        this._debouncedSearch = debounce(this._search.bind(this), SEARCH_DEBOUNCE);

        await this._super(...arguments);
        await this._loadBooks();
    },

    //--------------------------------------------------------------------------
    // Data
    //--------------------------------------------------------------------------

    async _loadBooks() {
        let data;
        try {
            data = await rpc("/baiboly/books");
        } catch {
            this._renderMessage(_t("The Bible could not be loaded. Please try again later."));
            return;
        }
        this.books = data.books;
        if (!this.books.length || !data.version) {
            this._renderMessage(_t("No Bible has been loaded yet."));
            return;
        }
        this.versionEl.textContent = data.version.name;
        this._renderBookMenu();

        const params = new URLSearchParams(window.location.search);
        const requested = this.books.find((book) => book.code === params.get("book"));
        if (requested) {
            const chapter = this._clampChapter(requested, parseInt(params.get("chapter"), 10));
            await this._select(requested, chapter || 1, parseInt(params.get("verse"), 10));
        } else {
            const preferred = this.books.find((book) => book.code === DEFAULT_BOOK_CODE);
            await this._select(preferred || this.books[0], preferred ? DEFAULT_CHAPTER : 1);
        }
    },

    _clampChapter(book, chapter) {
        return chapter >= 1 && chapter <= book.chapter_count ? chapter : 0;
    },

    async _select(book, chapter, verse) {
        this.currentBook = book;
        this.currentChapter = chapter;
        this._setSelectValue(".o_rhema_bible_book_toggle", book.name);
        this._setSelectValue(".o_rhema_bible_chapter_toggle", String(chapter));
        this._renderChapterMenu();

        const data = await rpc("/baiboly/chapter", { book_id: book.id, chapter });
        // A slower request for a chapter the visitor already navigated away from
        // must not overwrite what is on screen.
        if (this.currentBook !== book || this.currentChapter !== chapter) {
            return;
        }
        this.titleEl.textContent = _t("%(book)s Chapter %(chapter)s", {
            book: book.name,
            chapter,
        });
        this._renderVerses(data.verses);
        this._renderVerseMenu(data.verses);
        // Verse numbers are not always contiguous: editions differ on which
        // verses they carry, so fall back to the first one actually loaded.
        const numbers = data.verses.map((v) => v.number);
        this._goToVerse(numbers.includes(verse) ? verse : numbers[0], !numbers.includes(verse));
    },

    /**
     * Mark a verse as the selected one, and bring it into view unless it is
     * merely the default landing verse of a chapter the visitor just opened.
     *
     * @param {number} number
     * @param {boolean} [silent=false] do not scroll
     */
    _goToVerse(number, silent) {
        this.currentVerse = number;
        this._setSelectValue(".o_rhema_bible_verse_toggle", number ? String(number) : "");
        this._updateUrl();
        for (const row of this.versesEl.querySelectorAll(".o_rhema_bible_verse")) {
            row.classList.toggle(
                "o_rhema_bible_verse_active",
                parseInt(row.dataset.verse, 10) === number
            );
        }
        if (silent) {
            return;
        }
        const target = this.versesEl.querySelector(
            `.o_rhema_bible_verse[data-verse="${number}"]`
        );
        if (target) {
            // Scroll the reader pane only, never the page around it.
            this.versesEl.scrollTop +=
                target.getBoundingClientRect().top - this.versesEl.getBoundingClientRect().top;
        }
    },

    async _search() {
        const input = this.el.querySelector(".o_rhema_bible_search_input");
        const query = input.value.trim();
        if (query.length < MIN_SEARCH_LENGTH) {
            if (this.currentBook) {
                await this._select(this.currentBook, this.currentChapter);
            }
            return;
        }
        const data = await rpc("/baiboly/search", { query });
        if (input.value.trim() !== query) {
            return;
        }
        this.titleEl.textContent = _t('Results for "%s"', query);
        this._renderResults(data.results, data.truncated);
    },

    _updateUrl() {
        const url = new URL(window.location);
        url.searchParams.set("book", this.currentBook.code);
        url.searchParams.set("chapter", this.currentChapter);
        if (this.currentVerse) {
            url.searchParams.set("verse", this.currentVerse);
        } else {
            url.searchParams.delete("verse");
        }
        window.history.replaceState({}, "", url);
    },

    //--------------------------------------------------------------------------
    // Rendering
    //--------------------------------------------------------------------------

    _setSelectValue(toggleSelector, value) {
        this.el.querySelector(`${toggleSelector} .o_rhema_bible_select_value`).textContent = value;
    },

    _makeOption(label) {
        const option = document.createElement("button");
        option.type = "button";
        option.className = "o_rhema_bible_option";
        option.textContent = label;
        return option;
    },

    _renderBookMenu() {
        this.bookMenuEl.replaceChildren();
        for (const [testament, label] of [
            ["old", _t("Old Testament")],
            ["new", _t("New Testament")],
        ]) {
            const books = this.books.filter((book) => book.testament === testament);
            if (!books.length) {
                continue;
            }
            const heading = document.createElement("div");
            heading.className = "o_rhema_bible_menu_heading";
            heading.textContent = label;
            this.bookMenuEl.appendChild(heading);
            for (const book of books) {
                const option = this._makeOption(book.name);
                option.dataset.bookId = book.id;
                this.bookMenuEl.appendChild(option);
            }
        }
    },

    _renderChapterMenu() {
        this.chapterMenuEl.replaceChildren();
        for (let chapter = 1; chapter <= this.currentBook.chapter_count; chapter++) {
            const option = this._makeOption(String(chapter));
            option.dataset.chapter = chapter;
            this.chapterMenuEl.appendChild(option);
        }
    },

    _renderVerseMenu(verses) {
        this.verseMenuEl.replaceChildren();
        for (const verse of verses) {
            const option = this._makeOption(String(verse.number));
            option.dataset.verse = verse.number;
            this.verseMenuEl.appendChild(option);
        }
    },

    _renderVerses(verses) {
        if (!verses.length) {
            this._renderMessage(_t("This chapter is not available in this version."));
            return;
        }
        const list = document.createElement("div");
        list.className = "o_rhema_bible_verse_list";
        for (const verse of verses) {
            const row = this._makeVerse(verse.number, verse.text);
            row.dataset.verse = verse.number;
            list.appendChild(row);
        }
        this.versesEl.replaceChildren(list);
        this.versesEl.scrollTop = 0;
    },

    _renderResults(results, truncated) {
        if (!results.length) {
            this._renderMessage(_t("No verse matches your search."));
            return;
        }
        const list = document.createElement("div");
        list.className = "o_rhema_bible_verse_list";
        for (const result of results) {
            const item = this._makeVerse(
                `${result.book_name} ${result.chapter}:${result.number}`,
                result.text
            );
            item.classList.add("o_rhema_bible_result");
            item.dataset.bookId = result.book_id;
            item.dataset.chapter = result.chapter;
            item.dataset.verse = result.number;
            list.appendChild(item);
        }
        if (truncated) {
            const note = document.createElement("p");
            note.className = "o_rhema_bible_empty_hint text-center";
            note.textContent = _t("Only the first results are shown. Refine your search.");
            list.appendChild(note);
        }
        this.versesEl.replaceChildren(list);
        this.versesEl.scrollTop = 0;
    },

    _makeVerse(label, text) {
        const row = document.createElement("div");
        row.className = "o_rhema_bible_verse";
        const number = document.createElement("span");
        number.className = "o_rhema_bible_verse_number";
        number.textContent = label;
        const body = document.createElement("p");
        body.className = "o_rhema_bible_verse_text";
        body.textContent = text;
        row.append(number, body);
        return row;
    },

    _renderMessage(line) {
        const empty = document.createElement("div");
        empty.className = "o_rhema_bible_empty d-flex flex-column align-items-center text-center";
        empty.innerHTML =
            '<svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="currentColor" ' +
            'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' +
            '<path d="M4 19.5v-15A2.5 2.5 0 0 1 6.5 2H20v20H6.5a2.5 2.5 0 0 1 0-5H20"/></svg>';
        const first = document.createElement("p");
        first.className = "o_rhema_bible_empty_line";
        first.textContent = line;
        empty.appendChild(first);
        this.versesEl.replaceChildren(empty);
    },

    //--------------------------------------------------------------------------
    // Handlers
    //--------------------------------------------------------------------------

    _onBookSelected(ev) {
        const book = this.books.find((b) => b.id === parseInt(ev.currentTarget.dataset.bookId, 10));
        this._clearSearch();
        this._select(book, 1);
    },

    _onChapterSelected(ev) {
        this._clearSearch();
        this._select(this.currentBook, parseInt(ev.currentTarget.dataset.chapter, 10));
    },

    _onVerseSelected(ev) {
        this._goToVerse(parseInt(ev.currentTarget.dataset.verse, 10));
    },

    _onSearchInput() {
        this._debouncedSearch();
    },

    _onResultSelected(ev) {
        const { bookId, chapter, verse } = ev.currentTarget.dataset;
        const book = this.books.find((b) => b.id === parseInt(bookId, 10));
        this._clearSearch();
        this._select(book, parseInt(chapter, 10), parseInt(verse, 10));
    },

    _clearSearch() {
        this.el.querySelector(".o_rhema_bible_search_input").value = "";
    },
});

publicWidget.registry.rhemaBibleReader = BibleReader;

export default BibleReader;
