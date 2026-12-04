"""Тексты интерфейса на русском и английском."""
from __future__ import annotations

LANGS = {"ru": "Русский", "en": "English"}
_current = "ru"


def set_language(code: str) -> None:
    global _current
    _current = code if code in LANGS else "ru"


def current_language() -> str:
    return _current


def tr(key: str, **kw) -> str:
    text = TEXT[_current].get(key) or TEXT["en"].get(key) or key
    if kw:
        try:
            return text.format(**kw)
        except (KeyError, IndexError):
            return text
    return text


TEXT = {
"ru": {
    "app_title": "Sound Toolkit — измерения в акустическом волноводе",
    "menu_file": "Файл", "menu_open_files": "Открыть файлы для анализа…",
    "menu_open_folder": "Открыть папку с результатами", "menu_quit": "Выход",
    "menu_language": "Язык", "menu_help": "Справка", "menu_guide": "Краткая инструкция",
    "menu_about": "О программе",
    "tab_measure": "1. Измерение", "tab_analysis": "2. Анализ и сравнение",

    # устройства
    "grp_devices": "Звуковые устройства",
    "lbl_mic": "Микрофон:", "tip_mic": "Устройство, которое записывает звук в волноводе.",
    "lbl_speaker": "Динамик:", "tip_speaker": "Устройство, которое проигрывает тестовый сигнал.",
    "btn_refresh": "Обновить список",
    "tip_refresh": "Нажмите, если вы подключили или отключили микрофон либо колонки.",
    "chk_allapi": "Все аудио-API",
    "tip_allapi": "Показать устройства всех звуковых интерфейсов Windows (MME, WASAPI, ASIO…). "
                  "Обычно достаточно списка по умолчанию.",
    "lbl_level": "Уровень сигнала на входе:",
    "tip_level": "Пик сигнала с микрофона. Держите его в зелёной-жёлтой зоне; "
                 "красная зона и «ПЕРЕГРУЗ» искажают измерение.",
    "btn_test_mic": "Проверить микрофон",
    "tip_test_mic": "Показывает уровень с микрофона без воспроизведения сигнала — "
                    "удобно, чтобы настроить усиление.",
    "meter_idle": "выключен", "meter_clip": "ПЕРЕГРУЗ!",

    # сигнал
    "grp_signal": "Параметры сигнала",
    "lbl_type": "Тип сигнала:",
    "tip_type": "Синус — один тон; ЛЧМ (chirp) — плавное изменение частоты за один проход; "
                "Свип — ступенчатый перебор частот, каждая измеряется отдельно.",
    "type_sin": "Синус (одна частота)", "type_chirp": "ЛЧМ (chirp)", "type_sweep": "Свип (по ступеням)",
    "lbl_freq": "Частота:", "tip_freq": "Частота синусоидального сигнала.",
    "lbl_fstart": "Начальная частота:", "tip_fstart": "С какой частоты начинается сигнал.",
    "lbl_fend": "Конечная частота:", "tip_fend": "На какой частоте сигнал заканчивается. "
                                                 "Должна быть ниже половины частоты дискретизации.",
    "lbl_fstep": "Шаг по частоте:", "tip_fstep": "Через сколько герц переходить к следующей частоте.",
    "lbl_sweep_pause": "Пауза между частотами:", "tip_sweep_pause": "Пауза после измерения каждой частоты.",
    "lbl_duration": "Длительность:", "tip_duration": "Длительность одного сигнала (для свипа — на каждую частоту).",
    "lbl_cycles": "Число циклов:", "tip_cycles": "Сколько раз повторить измерение. Спектры усредняются.",
    "lbl_cycle_pause": "Пауза между циклами:", "tip_cycle_pause": "Пауза между повторами одного и того же сигнала.",
    "lbl_amp": "Громкость сигнала:",
    "tip_amp": "Доля от максимальной громкости сигнала. 100 % — как в прежней версии программы. "
               "Для сравнения TL с эталоном используйте одинаковую громкость.",
    "lbl_fs": "Частота дискретизации:",
    "tip_fs": "Сколько отсчётов в секунду. 44100 или 48000 Гц подходят большинству звуковых карт.",
    "u_hz": "Гц", "u_khz": "кГц", "u_s": "с", "u_pct": "%",

    # сохранение
    "grp_save": "Куда сохранять результаты",
    "tip_dir": "Каждое измерение сохраняется в отдельную папку с датой и временем.",
    "btn_browse_dir": "Выбрать папку…", "tip_browse_dir": "Выбрать другую папку для результатов.",
    "btn_open_dir": "Открыть папку", "tip_open_dir": "Открыть папку с результатами в проводнике.",

    # запуск
    "btn_start": "▶  Начать измерение", "tip_start": "Проиграть сигнал и записать отклик волновода.",
    "btn_stop": "■  Остановить",
    "tip_stop": "Прервать измерение. Уже полученные данные будут сохранены.",
    "estimate_single": "Ожидаемая длительность: {time} ({cycles} цикл(ов)).",
    "estimate_sweep": "Ожидаемая длительность: {time} ({n} частот × {cycles} цикл(ов)).",
    "val_no_audio": "Не удалось загрузить звуковую библиотеку — запись недоступна.",
    "val_no_devices": "Не найден микрофон или динамик. Подключите устройство и нажмите «Обновить список».",
    "val_f_range": "Начальная частота должна быть меньше конечной.",
    "val_nyquist": "Частота {fmax} Гц должна быть ниже {nyq} Гц (половина частоты дискретизации). "
                   "Уменьшите частоту или увеличьте частоту дискретизации.",
    "val_too_many": "Слишком много частот ({n}). Увеличьте шаг.",
    "status_idle": "Готово к измерению.",
    "status_starting": "Запуск…",
    "status_stopping": "Останавливаю…",
    "status_cancelled": "Измерение остановлено, данных для сохранения нет.",
    "status_sweep": "Частота {freq} Гц ({idx} из {n}), цикл {cycle} из {cycles}. Осталось ≈ {left}.",
    "status_single": "Цикл {cycle} из {cycles}. Осталось ≈ {left}.",
    "status_done": "Готово! Результаты сохранены в папку:\n{path}",
    "status_done_partial": "Измерение остановлено. Сохранено частично ({n}):\n{path}",
    "status_clipped": "⚠ Сигнал на входе был перегружен — уменьшите усиление микрофона и повторите.",
    "added_to_analysis": "Результат добавлен на вкладку «Анализ и сравнение».",
    "preview_wait": "Здесь появится спектр после первого цикла измерения",
    "preview_title": "Спектр записанного сигнала",
    "preview_title_sweep": "Отклик по частотам",
    "y_amp": "Амплитуда, отн. ед.", "y_db": "Уровень, дБ (отн. максимума)", "y_tl": "TL, дБ",
    "x_freq": "Частота, {unit}",

    # анализ
    "grp_meas": "Измерения для сравнения",
    "tip_list": "Галочка — показывать на графике. Двойной щелчок — переименовать.",
    "hint_drop": "Можно перетащить файлы .wav или .txt прямо в окно программы.",
    "btn_add_files": "Добавить файлы…", "tip_add_files": "Добавить записи (.wav) или спектры (.txt).",
    "btn_remove": "Убрать", "tip_remove": "Убрать выбранные измерения из списка (файлы не удаляются).",
    "btn_clear": "Очистить", "tip_clear": "Убрать все измерения из списка.",
    "grp_ref": "Эталон (reference)",
    "ref_none": "Эталон не выбран. Он нужен для расчёта TL.",
    "ref_prefix": "Эталон: ",
    "btn_ref_load": "Загрузить…", "tip_ref_load": "Выбрать файл с эталонным измерением (без образца).",
    "btn_ref_sel": "Из списка", "tip_ref_sel": "Сделать эталоном измерение, выбранное в списке.",
    "btn_ref_clear": "Сбросить", "tip_ref_clear": "Убрать эталон.",
    "grp_view": "Что показывать",
    "lbl_mode": "Режим:",
    "tip_mode": "Спектры — амплитуда по частоте. TL — передаточные потери 20·lg(сигнал/эталон). "
                "«TL и спектры» — оба графика друг под другом.",
    "mode_spectrum": "Спектры", "mode_tl": "Передаточные потери (TL)", "mode_both": "TL и спектры",
    "lbl_xunit": "Ось частоты:", "tip_xunit": "Единицы по горизонтальной оси.",
    "chk_xlog": "Логарифмическая ось частоты", "tip_xlog": "Логарифмический масштаб по горизонтали.",
    "chk_ydb": "Спектр в децибелах", "tip_ydb": "Показывать амплитуду в дБ относительно максимума. "
                                                "Не влияет на TL — он всегда в дБ.",
    "chk_range_auto": "Диапазон частот выбирать автоматически",
    "tip_range_auto": "Показывается значимая часть спектра (или полоса фильтра, если он включён).",
    "lbl_xmin": "От:", "tip_xmin": "Левая граница графика.",
    "lbl_xmax": "До:", "tip_xmax": "Правая граница графика.",
    "grp_filter": "Фильтр",
    "chk_filter": "Применить полосовой фильтр Баттерворта",
    "tip_filter": "Подавляет всё вне выбранной полосы — и у измерений, и у эталона.",
    "lbl_flow": "Нижняя частота:", "tip_flow": "Нижняя граница полосы пропускания.",
    "lbl_fhigh": "Верхняя частота:", "tip_fhigh": "Верхняя граница полосы пропускания.",
    "lbl_forder": "Порядок фильтра:", "tip_forder": "Чем больше порядок, тем круче срезы полосы.",
    "title_spectrum": "Спектры", "title_tl": "Передаточные потери: 20·lg(сигнал / эталон)",
    "plot_empty": "Добавьте измерения слева — они появятся здесь",
    "plot_need_ref": "Для расчёта TL выберите эталон (кнопки в блоке «Эталон»)",
    "note_interp": "Частотные сетки измерения и эталона различаются — эталон интерполирован.",

    # график
    "plot_save_png": "Сохранить PNG", "tip_plot_save_png": "Сохранить график в файл PNG (высокое разрешение, 300 dpi).",
    "plot_save_as": "Сохранить как…", "tip_plot_save_as": "Сохранить график в PNG, SVG (вектор), PDF или JPEG.",
    "plot_copy": "Копировать", "tip_plot_copy": "Скопировать график в буфер обмена, чтобы вставить в Word или презентацию.",
    "plot_csv": "Данные (CSV)", "tip_plot_csv": "Сохранить числа с графика в таблицу CSV.",
    "tb_home": "Исходный масштаб", "tb_pan": "Перемещение графика (зажмите левую кнопку мыши)",
    "tb_zoom": "Увеличение: выделите область мышью",
    "plot_save_dialog": "Сохранить график", "plot_saved": "Сохранено: {path}",
    "plot_copied": "График скопирован в буфер обмена.",
    "err_save_plot": "Не удалось сохранить файл:\n{detail}",
    "csv_panel": "график", "csv_curve": "кривая", "csv_freq": "частота_Гц", "csv_value": "значение",

    # диалоги
    "dlg_error": "Ошибка", "dlg_info": "Подсказка",
    "dlg_choose_dir": "Папка для результатов", "dlg_open_files": "Выберите файлы",
    "dlg_open_ref": "Выберите файл эталона",
    "filter_files": "Записи и спектры (*.wav *.txt *.csv);;Все файлы (*)",
    "msg_select_first": "Сначала выберите измерение в списке.",
    "dlg_quit_title": "Выход", "dlg_quit_running": "Идёт измерение. Остановить его и выйти?",
    "guide_text": (
        "<h3>Как измерить</h3><ol>"
        "<li>Вкладка <b>«Измерение»</b>: выберите микрофон и динамик.</li>"
        "<li>Нажмите <b>«Проверить микрофон»</b> и убедитесь, что уровень в зелёной-жёлтой зоне.</li>"
        "<li>Задайте тип и параметры сигнала (подсказка есть у каждого поля).</li>"
        "<li>Нажмите <b>«Начать измерение»</b>. Результат появится на графике и сохранится в папку.</li></ol>"
        "<h3>Как сравнить</h3><ol>"
        "<li>Вкладка <b>«Анализ и сравнение»</b>: новые измерения добавляются сами; "
        "старые можно добавить кнопкой или перетащить в окно.</li>"
        "<li>Для передаточных потерь выберите <b>эталон</b> и режим «TL».</li>"
        "<li>График сохраняется кнопками над ним: PNG, SVG, PDF, в буфер обмена или числа в CSV.</li></ol>"),
    "about_text": "<b>Sound Toolkit {version}</b><br>Генерация, запись и анализ звука "
                  "в акустическом волноводе.<br><br><a href=\"{url}\">{url}</a>",

    # ошибки
    "err_signal_type": "Неизвестный тип сигнала: {name}.",
    "err_signal_short": "Сигнал слишком короткий.",
    "err_filter_order_freq": "Фильтр: нижняя частота должна быть больше нуля и меньше верхней.",
    "err_filter_nyquist": "Фильтр: верхняя частота должна быть ниже {nyq:g} Гц (половина частоты "
                          "дискретизации записи).",
    "err_filter_order": "Фильтр: порядок должен быть не меньше 1.",
    "err_file_unreadable": "Не удалось прочитать файл «{file}»:\n{detail}",
    "err_file_format": "Файл «{file}» не похож на запись или спектр: нужны два столбца чисел "
                       "(частота, амплитуда) либо звуковой .wav.",
    "err_file_missing": "Файл не найден: {file}",
    "err_file_type": "Тип файла «{file}» не поддерживается. Используйте .wav или .txt.",
    "err_no_overlap": "Диапазоны частот измерения и эталона не пересекаются — TL посчитать нельзя.",
    "err_no_audio_lib": "Звуковая библиотека (sounddevice/PortAudio) недоступна: {detail}",
    "err_audio": "Ошибка звукового устройства:\n{detail}",
    "err_audio_settings": "Выбранные устройства не поддерживают такие параметры (частота "
                          "дискретизации, моно). Попробуйте другие устройства или частоту "
                          "дискретизации.\n\n{detail}",
    "err_save": "Не удалось сохранить результаты:\n{detail}",
    "err_dir": "В выбранную папку нельзя записывать:\n{detail}",
},
"en": {
    "app_title": "Sound Toolkit — acoustic waveguide measurements",
    "menu_file": "File", "menu_open_files": "Open files for analysis…",
    "menu_open_folder": "Open results folder", "menu_quit": "Exit",
    "menu_language": "Language", "menu_help": "Help", "menu_guide": "Quick guide",
    "menu_about": "About",
    "tab_measure": "1. Measurement", "tab_analysis": "2. Analysis & comparison",

    "grp_devices": "Sound devices",
    "lbl_mic": "Microphone:", "tip_mic": "The device that records sound in the waveguide.",
    "lbl_speaker": "Speaker:", "tip_speaker": "The device that plays the test signal.",
    "btn_refresh": "Refresh list",
    "tip_refresh": "Click after plugging in or unplugging a microphone or speakers.",
    "chk_allapi": "All audio APIs",
    "tip_allapi": "Show devices of every Windows audio interface (MME, WASAPI, ASIO…). "
                  "The default list is usually enough.",
    "lbl_level": "Input signal level:",
    "tip_level": "Peak of the microphone signal. Keep it in the green-yellow zone; "
                 "red and “CLIPPING” distort the measurement.",
    "btn_test_mic": "Test microphone",
    "tip_test_mic": "Shows the microphone level without playing anything — handy for setting the gain.",
    "meter_idle": "off", "meter_clip": "CLIPPING!",

    "grp_signal": "Signal parameters",
    "lbl_type": "Signal type:",
    "tip_type": "Sine — a single tone; Chirp — frequency glides in one pass; "
                "Sweep — stepped frequencies, each measured separately.",
    "type_sin": "Sine (single frequency)", "type_chirp": "Chirp", "type_sweep": "Stepped sweep",
    "lbl_freq": "Frequency:", "tip_freq": "Frequency of the sine signal.",
    "lbl_fstart": "Start frequency:", "tip_fstart": "Frequency at which the signal starts.",
    "lbl_fend": "End frequency:", "tip_fend": "Frequency at which the signal ends. "
                                              "Must be below half of the sampling rate.",
    "lbl_fstep": "Frequency step:", "tip_fstep": "How many hertz to move between steps.",
    "lbl_sweep_pause": "Pause between steps:", "tip_sweep_pause": "Pause after each frequency is measured.",
    "lbl_duration": "Duration:", "tip_duration": "Duration of one signal (per frequency for a sweep).",
    "lbl_cycles": "Cycles:", "tip_cycles": "How many times to repeat the measurement. Spectra are averaged.",
    "lbl_cycle_pause": "Pause between cycles:", "tip_cycle_pause": "Pause between repeats of the same signal.",
    "lbl_amp": "Signal volume:",
    "tip_amp": "Fraction of full-scale volume. 100 % matches the previous program version. "
               "Use the same volume for the sample and the reference when computing TL.",
    "lbl_fs": "Sampling rate:",
    "tip_fs": "Samples per second. 44100 or 48000 Hz suits most sound cards.",
    "u_hz": "Hz", "u_khz": "kHz", "u_s": "s", "u_pct": "%",

    "grp_save": "Where to save results",
    "tip_dir": "Every measurement is saved in its own folder named by date and time.",
    "btn_browse_dir": "Choose folder…", "tip_browse_dir": "Choose a different results folder.",
    "btn_open_dir": "Open folder", "tip_open_dir": "Open the results folder in Explorer.",

    "btn_start": "▶  Start measurement", "tip_start": "Play the signal and record the waveguide response.",
    "btn_stop": "■  Stop",
    "tip_stop": "Abort the measurement. Data collected so far is saved.",
    "estimate_single": "Estimated duration: {time} ({cycles} cycle(s)).",
    "estimate_sweep": "Estimated duration: {time} ({n} frequencies × {cycles} cycle(s)).",
    "val_no_audio": "The audio library could not be loaded — recording is unavailable.",
    "val_no_devices": "No microphone or speaker found. Plug a device in and click “Refresh list”.",
    "val_f_range": "Start frequency must be lower than end frequency.",
    "val_nyquist": "Frequency {fmax} Hz must be below {nyq} Hz (half the sampling rate). "
                   "Lower the frequency or raise the sampling rate.",
    "val_too_many": "Too many frequencies ({n}). Increase the step.",
    "status_idle": "Ready to measure.",
    "status_starting": "Starting…",
    "status_stopping": "Stopping…",
    "status_cancelled": "Measurement stopped; there was no data to save.",
    "status_sweep": "Frequency {freq} Hz ({idx} of {n}), cycle {cycle} of {cycles}. About {left} left.",
    "status_single": "Cycle {cycle} of {cycles}. About {left} left.",
    "status_done": "Done! Results saved to:\n{path}",
    "status_done_partial": "Measurement stopped. Partially saved ({n}):\n{path}",
    "status_clipped": "⚠ The input was clipping — lower the microphone gain and repeat.",
    "added_to_analysis": "The result was added to the “Analysis & comparison” tab.",
    "preview_wait": "The spectrum will appear here after the first cycle",
    "preview_title": "Spectrum of the recorded signal",
    "preview_title_sweep": "Frequency response",
    "y_amp": "Amplitude, a.u.", "y_db": "Level, dB (re maximum)", "y_tl": "TL, dB",
    "x_freq": "Frequency, {unit}",

    "grp_meas": "Measurements to compare",
    "tip_list": "Tick to show on the plot. Double-click to rename.",
    "hint_drop": "You can drag .wav or .txt files into the window.",
    "btn_add_files": "Add files…", "tip_add_files": "Add recordings (.wav) or spectra (.txt).",
    "btn_remove": "Remove", "tip_remove": "Remove the selected measurements from the list (files are kept).",
    "btn_clear": "Clear", "tip_clear": "Remove all measurements from the list.",
    "grp_ref": "Reference",
    "ref_none": "No reference chosen. It is needed to compute TL.",
    "ref_prefix": "Reference: ",
    "btn_ref_load": "Load…", "tip_ref_load": "Pick a file with the reference measurement (no sample).",
    "btn_ref_sel": "From list", "tip_ref_sel": "Use the measurement selected in the list as the reference.",
    "btn_ref_clear": "Reset", "tip_ref_clear": "Remove the reference.",
    "grp_view": "What to show",
    "lbl_mode": "Mode:",
    "tip_mode": "Spectra — amplitude vs frequency. TL — transmission loss 20·lg(signal/reference). "
                "“TL and spectra” — both plots stacked.",
    "mode_spectrum": "Spectra", "mode_tl": "Transmission loss (TL)", "mode_both": "TL and spectra",
    "lbl_xunit": "Frequency axis:", "tip_xunit": "Units on the horizontal axis.",
    "chk_xlog": "Logarithmic frequency axis", "tip_xlog": "Logarithmic horizontal scale.",
    "chk_ydb": "Spectrum in decibels", "tip_ydb": "Show amplitude in dB relative to the maximum. "
                                                 "TL is always in dB.",
    "chk_range_auto": "Choose frequency range automatically",
    "tip_range_auto": "Shows the significant part of the spectrum (or the filter band when enabled).",
    "lbl_xmin": "From:", "tip_xmin": "Left edge of the plot.",
    "lbl_xmax": "To:", "tip_xmax": "Right edge of the plot.",
    "grp_filter": "Filter",
    "chk_filter": "Apply Butterworth band-pass filter",
    "tip_filter": "Suppresses everything outside the band — for samples and the reference alike.",
    "lbl_flow": "Low frequency:", "tip_flow": "Lower edge of the pass band.",
    "lbl_fhigh": "High frequency:", "tip_fhigh": "Upper edge of the pass band.",
    "lbl_forder": "Filter order:", "tip_forder": "Higher order gives steeper band edges.",
    "title_spectrum": "Spectra", "title_tl": "Transmission loss: 20·lg(signal / reference)",
    "plot_empty": "Add measurements on the left — they will appear here",
    "plot_need_ref": "Choose a reference to compute TL (buttons in the “Reference” box)",
    "note_interp": "Measurement and reference frequency grids differ — the reference was interpolated.",

    "plot_save_png": "Save PNG", "tip_plot_save_png": "Save the plot as a PNG file (high resolution, 300 dpi).",
    "plot_save_as": "Save as…", "tip_plot_save_as": "Save the plot as PNG, SVG (vector), PDF or JPEG.",
    "plot_copy": "Copy", "tip_plot_copy": "Copy the plot to the clipboard to paste into Word or slides.",
    "plot_csv": "Data (CSV)", "tip_plot_csv": "Save the plotted numbers as a CSV table.",
    "tb_home": "Reset view", "tb_pan": "Pan (hold the left mouse button)",
    "tb_zoom": "Zoom: drag a rectangle",
    "plot_save_dialog": "Save plot", "plot_saved": "Saved: {path}",
    "plot_copied": "The plot was copied to the clipboard.",
    "err_save_plot": "Could not save the file:\n{detail}",
    "csv_panel": "plot", "csv_curve": "curve", "csv_freq": "frequency_Hz", "csv_value": "value",

    "dlg_error": "Error", "dlg_info": "Hint",
    "dlg_choose_dir": "Results folder", "dlg_open_files": "Choose files",
    "dlg_open_ref": "Choose the reference file",
    "filter_files": "Recordings and spectra (*.wav *.txt *.csv);;All files (*)",
    "msg_select_first": "Select a measurement in the list first.",
    "dlg_quit_title": "Exit", "dlg_quit_running": "A measurement is running. Stop it and exit?",
    "guide_text": (
        "<h3>How to measure</h3><ol>"
        "<li>On the <b>“Measurement”</b> tab pick a microphone and a speaker.</li>"
        "<li>Click <b>“Test microphone”</b> and make sure the level is in the green-yellow zone.</li>"
        "<li>Set the signal type and parameters (every field has a tooltip).</li>"
        "<li>Click <b>“Start measurement”</b>. The result is plotted and saved to the folder.</li></ol>"
        "<h3>How to compare</h3><ol>"
        "<li>On the <b>“Analysis &amp; comparison”</b> tab new measurements are added automatically; "
        "add older ones with the button or drag them into the window.</li>"
        "<li>For transmission loss choose a <b>reference</b> and the “TL” mode.</li>"
        "<li>Save the plot with the buttons above it: PNG, SVG, PDF, clipboard, or numbers as CSV.</li></ol>"),
    "about_text": "<b>Sound Toolkit {version}</b><br>Generation, recording and analysis of sound "
                  "in an acoustic waveguide.<br><br><a href=\"{url}\">{url}</a>",

    "err_signal_type": "Unknown signal type: {name}.",
    "err_signal_short": "The signal is too short.",
    "err_filter_order_freq": "Filter: the low frequency must be above zero and below the high frequency.",
    "err_filter_nyquist": "Filter: the high frequency must be below {nyq:g} Hz (half the sampling "
                          "rate of the recording).",
    "err_filter_order": "Filter: the order must be at least 1.",
    "err_file_unreadable": "Could not read the file “{file}”:\n{detail}",
    "err_file_format": "The file “{file}” does not look like a recording or spectrum: expected two "
                       "columns of numbers (frequency, amplitude) or a .wav sound file.",
    "err_file_missing": "File not found: {file}",
    "err_file_type": "The file type of “{file}” is not supported. Use .wav or .txt.",
    "err_no_overlap": "The measurement and reference frequency ranges do not overlap — TL cannot be computed.",
    "err_no_audio_lib": "The audio library (sounddevice/PortAudio) is unavailable: {detail}",
    "err_audio": "Sound device error:\n{detail}",
    "err_audio_settings": "The chosen devices do not support these settings (sampling rate, mono). "
                          "Try other devices or another sampling rate.\n\n{detail}",
    "err_save": "Could not save the results:\n{detail}",
    "err_dir": "The chosen folder is not writable:\n{detail}",
},
}
