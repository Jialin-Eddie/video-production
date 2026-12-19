"""Separate shipping defaults from opt-in design experiments."""
DEFAULTS = dict(rank='revision', gap='combined', bridge='revision', scale='revision')
CANDIDATES = ('original', 'layout', 'motion', 'combined', 'creative')
def choose(c, kind):
    study=c.get('study',DEFAULTS[kind])
    if study not in CANDIDATES+('shape','color','revision'):
        raise ValueError('unknown chart study: '+str(study))
    return dict(c,study=study)
