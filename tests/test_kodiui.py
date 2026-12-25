# -*- coding: utf-8 -*-
"""
Tests for the progress dialog

SPDX-License-Identifier: MIT
"""

import unittest

from tests import support

support.init_app_context()

from resources.lib.kodi.kodiui import KodiProgressDialog, KodiUI

DOWNLOAD = 30955
UPDATE = 30956


class EnteredTextTest(unittest.TestCase):
    """The keyboard a search opens."""

    def setUp(self):
        support.install_kodi_stubs()
        import tests.support as module
        self.keyboard = module._Keyboard
        self.keyboard.calls = []
        self.keyboard.entered = None
        self.addCleanup(setattr, self.keyboard, 'entered', None)
        self.ui = KodiUI()

    def test_it_asks_for_a_search_term(self):
        self.keyboard.entered = 'Rosenheim'
        self.assertEqual(self.ui.get_entered_text('', 'Suche'),
                         ('Rosenheim', True))

    def test_nothing_entered_keeps_what_was_there(self):
        self.assertEqual(self.ui.get_entered_text('Bergdoktor', 'Suche'),
                         ('Bergdoktor', False))

    def test_whether_the_text_is_hidden_is_a_bool(self):
        # Kodi types it bool and refuses an int, which ended a new search in
        # an error notification instead of a keyboard.
        self.ui.get_entered_text('', 'Suche')
        self.ui.get_entered_text('', 'Passwort', hidden=True)
        self.assertEqual([call[2] for call in self.keyboard.calls], [False, True])


class ProgressDialogTest(unittest.TestCase):
    """One dialog, two phases.

    The update downloads the film list and then imports it, and the dialog
    has to say which of the two is running rather than sitting at
    "downloading, 100%" through the second one.
    """

    def setUp(self):
        self.addon = support.Addon(strings={DOWNLOAD: 'Database update in progress',
                                            UPDATE: 'Mediathek Database Update'})
        support.init_app_context(addon=self.addon)
        self.dialog = KodiProgressDialog()

    def _shown(self):
        return support.progress_dialogs()[0]

    def test_the_first_phase_opens_the_dialog_with_its_heading(self):
        self.dialog.create(DOWNLOAD)
        self.assertEqual(self._shown().creates, [('Database update in progress', '')])

    def test_the_second_phase_keeps_the_dialog_and_changes_the_heading(self):
        self.dialog.create(DOWNLOAD)
        self.dialog.update(100)
        self.dialog.create(UPDATE, 'Filmliste-akt')
        self.assertEqual(len(support.progress_dialogs()), 1,
                         'the same dialog has to carry on')
        self.assertEqual(self._shown().updates[-1],
                         (0, 'Mediathek Database Update', 'Filmliste-akt'))

    def test_the_bar_goes_back_to_zero_for_the_second_phase(self):
        self.dialog.create(DOWNLOAD)
        self.dialog.update(100)
        self.dialog.create(UPDATE)
        (percent, _, _) = self._shown().updates[-1]
        self.assertEqual(percent, 0)

    def test_missing_texts_reach_kodi_as_empty_strings(self):
        # Kodi logs a deprecation warning for every None it gets for a string.
        self.dialog.create(DOWNLOAD)
        self.dialog.update(50, message='Filmliste-akt')
        self.dialog.create(UPDATE)
        self.assertEqual(self._shown().updates,
                         [(50, '', 'Filmliste-akt'), (0, 'Mediathek Database Update', '')])

    def test_closing_lets_go_of_the_dialog(self):
        self.dialog.create(DOWNLOAD)
        self.dialog.close()
        self.assertTrue(self._shown().closed)
        self.assertIsNone(self.dialog.pgdialog)


if __name__ == '__main__':
    unittest.main()
