"""Fixed allowlist for static artwork, shared by operator and visitor servers."""
LANDSCAPE_PATHS = frozenset(
    f'/landscape-art/oak-{form}{season}.webp' for form in ('','tall-') for season in ('spring','summer','autumn','winter')
) | frozenset(
    f'/landscape-art/{kind}-painted.webp' for kind in ('fern','grass','sedge','clover','goldenrod','forb')
) | frozenset(('/landscape-art/cumulus-wonder.webp','/landscape-art/ground-pigment-wonder.webp'))

LANDSCAPE_PATHS |= frozenset(f'/landscape-art/{n}.webp' for n in (
    'oak-story-spring','oak-story-tall','oak-story-autumn','oak-story-winter',
    'fern-story','grass-story','goldenrod-story','clover-story'))

CLOSE_PATHS=frozenset(f'/close-art/{name}.webp' for name in (
    'floor','bank','trunk','leaf','seedling','fungus','worm','deadwood','mouse',
    'pondweed','frog','snail','dragonfly','nymph','sedge'))
CLOSE_PAGES={'/close':('close.html','text/html'),'/close.js':('close.js','text/javascript'),
             '/close-art.js':('close-art.js','text/javascript'),'/close.css':('close.css','text/css')}
