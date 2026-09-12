{
    'name': 'Rhema Madagascar Radio',
    'version': '18.0.1.7.0',
    'summary': 'Web radio page, its programme grid and the song requests it receives',
    'description': """
Adds the /radio page of the Rhema Madagascar website: a player for the church's
live stream, the programme on air right now, and the day's schedule.

The stream address and the social links are settings rather than markup, under
the Radio app's own Settings, so the church can move its stream without a deploy.

rm.radio.program holds the schedule, editable from Radio > Programs. A programme
runs every day or on one weekday, and may cross midnight so a night slot needs no
splitting in two.

rm.radio.song.request collects what visitors ask for from the page. A request
arrives to review, never straight on air, and reviewers are told about it.

Playback follows the visitor: a small bar at the bottom of every page picks the
stream back up after a page load, so browsing the site does not end the listening.
""",
    'author': 'Henintsoa Moria aka Pops',
    'category': 'Custom/Rhema Mada',
    'depends': ['rm_base', 'website', 'mail'],
    'data': [
        'security/rm_radio_groups.xml',
        'security/ir.model.access.csv',
        'views/rm_radio_program_views.xml',
        'views/rm_radio_song_request_views.xml',
        'views/res_config_settings.xml',
        'views/radio_templates.xml',
        'views/radio_bar_templates.xml',
        'views/snippets.xml',
        'views/rm_radio_menus.xml',
    ],
    'assets': {
        'web.assets_frontend': [
            'rm_radio/static/src/scss/rm_radio.scss',
            'rm_radio/static/src/js/radio_stream.js',
            'rm_radio/static/src/js/radio_player.js',
            'rm_radio/static/src/js/radio_bar.js',
        ],
        'web.assets_backend': [
            'rm_radio/static/src/js/float_time_picker_field.js',
            'rm_radio/static/src/xml/float_time_picker.xml',
        ],
    },
    'installable': True,
    'application': True,
    'license': 'LGPL-3',
}
