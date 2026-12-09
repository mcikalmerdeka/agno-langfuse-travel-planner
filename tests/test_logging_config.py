import logging

from travelplanner import logging_config


def test_quiet_noisy_loggers_silences_fonttools():
    logging.getLogger("fontTools").setLevel(logging.NOTSET)

    logging_config.quiet_noisy_loggers()

    assert logging.getLogger("fontTools.subset").getEffectiveLevel() >= logging.WARNING
