from odoo import http
from odoo.http import request

SEARCH_LIMIT = 40


class RmBibleController(http.Controller):
    """JSON endpoints backing the Bible reader snippet.

    The reader is rendered client side so the snippet keeps working after the
    website builder flattens the page arch: only the static shell is ever saved,
    the book list and the verses always come from these routes.

    Every route resolves the version from the language of the request, so the
    English page reads the King James Version and the French one the Louis
    Segond, each with its own versification.
    """

    def _version(self):
        return request.env['rm.bible.version']._for_lang(request.env.lang)

    @http.route('/baiboly/books', type='json', auth='public', website=True, readonly=True)
    def bible_books(self):
        version = self._version()
        books = request.env['rm.bible.book'].search([])
        # How many chapters a book has depends on the version: the Malagasy 1865
        # follows the Hebrew division, where Joel runs to 4 chapters and Malachi
        # only to 3. Counting the loaded text keeps the reader honest about the
        # version it is showing; rm.bible.book.chapter_count is the canonical
        # count and only serves as a fallback.
        chapters = {}
        if version:
            grouped = request.env['rm.bible.verse']._read_group(
                [('version_id', '=', version.id)], ['book_id'], ['chapter:max'],
            )
            chapters = {book.id: count for book, count in grouped}
        return {
            'version': {
                'id': version.id,
                'name': version.name,
            } if version else None,
            'books': [{
                'id': book.id,
                'code': book.code,
                'name': book.name,
                'testament': book.testament,
                'chapter_count': chapters.get(book.id) or book.chapter_count,
            } for book in books],
        }

    @http.route('/baiboly/chapter', type='json', auth='public', website=True, readonly=True)
    def bible_chapter(self, book_id, chapter):
        version = self._version()
        book = request.env['rm.bible.book'].browse(int(book_id)).exists()
        if not book or not version:
            return {'verses': []}
        verses = request.env['rm.bible.verse'].search([
            ('version_id', '=', version.id),
            ('book_id', '=', book.id),
            ('chapter', '=', int(chapter)),
        ])
        return {
            'book_id': book.id,
            'book_name': book.name,
            'chapter': int(chapter),
            'verses': [{'number': verse.number, 'text': verse.text} for verse in verses],
        }

    @http.route('/baiboly/verse-of-the-day', type='json', auth='public', website=True, readonly=True)
    def bible_verse_of_the_day(self):
        """Today's verse, for the home page banner.

        Returns an empty payload rather than an error when nothing resolves: the
        banner ships with a verse of its own and keeps showing it.
        """
        daily = request.env['rm.bible.daily.verse']
        return daily._today_payload(daily._today(), request.env.lang)

    @http.route('/baiboly/search', type='json', auth='public', website=True, readonly=True)
    def bible_search(self, query):
        query = (query or '').strip()
        version = self._version()
        if len(query) < 3 or not version:
            return {'results': [], 'truncated': False}
        verses = request.env['rm.bible.verse'].search(
            [('version_id', '=', version.id), ('text', 'ilike', query)],
            limit=SEARCH_LIMIT + 1,
        )
        return {
            'results': [{
                'book_id': verse.book_id.id,
                'book_name': verse.book_id.name,
                'chapter': verse.chapter,
                'number': verse.number,
                'text': verse.text,
            } for verse in verses[:SEARCH_LIMIT]],
            'truncated': len(verses) > SEARCH_LIMIT,
        }
