# Claude Code çizgi film stüdyosu

Claude Code için **15 beceri ve 9 ajan**: fikirden senaryoya, storyboard'dan 3D animasyona, sesten kontrol edilmiş MP4'e kadar bir çizgi film hattı.

*15 skills and 9 subagents that turn Claude Code into a small cartoon studio. Finished films are in Turkish; the instruction files are written in Russian.*

## Ne yapar?
| Bölüm | Beceriler |
|---|---|
| Yönetim | `cartoon-showrunner` |
| Hikâye | `cartoon-screenwriter`, `story-diamond`, `kids-song-writer` |
| Görsel dünya | `character-bible`, `world-builder`, `storyboard-master`, `cartoon-director` |
| Üretim | `cartoon-animator` (Blender), `veo-prompt-master`, `voice-director`, `cartoon-editor` (FFmpeg, Remotion) |
| Kontrol ve yayın | `continuity-checker`, `quality-controller`, `youtube-producer` |

Ücretli üretimden ve yayından önce durur, senin onayını bekler. Yayını kendisi yapmaz.

## Gerekenler
Claude Code, Python 3, [Blender 5](https://www.blender.org), [FFmpeg](https://ffmpeg.org). İsteğe bağlı: Node.js ile Remotion.
```bash
pip install numpy pillow edge-tts faster-whisper
```

## Kurulum
```bash
git clone https://github.com/lesbekm/claude-cizgi-film-studyosu
cd claude-cizgi-film-studyosu
```
1. `config/studio.json` içinde Blender yolunu ve `runtime` klasörünü kendi bilgisayarına göre değiştir.
2. Klasörde `claude` çalıştır ve yaz: `/cartoon-showrunner 45 saniyelik, 4-6 yaş için bir çizgi film`

Remotion başlık kartları için `runtime/remotion` klasöründe: `npm i remotion @remotion/cli react react-dom`

## Bilmen gerekenler
- Yönerge dosyaları Rusçadır. Yanıt dilini `CLAUDE.md` ve ajan dosyalarından değiştirebilirsin.
- Windows 11'de denendi. macOS ve Linux'ta denenmedi.
- Betiklerle 63 saniyelik bir deneme filmi üretildi. Dokuz ajanın birlikte çalıştığı tam akış henüz uçtan uca denenmedi.
- `edge-tts` yalnızca taslak ses içindir ve metni Microsoft sunucusuna gönderir.
- `config/studio.json` içindeki kredi değerleri bizim ölçümümüzdür, güncel fiyatı hizmetin kendi sayfasından kontrol et.

## İsteğe bağlı ek beceriler
Bazı yönergeler bunları önerir. Başkalarının çalışmasıdır, bu depoya kopyalanmadı:
- [DirectorSKILL](https://github.com/wuwangzhang1216/DirectorSKILL), [cinema-skills](https://github.com/DenisHumen/cinema-skills), [screenwriting-skills](https://github.com/jtydhr88/screenwriting-skills) (MIT)
- [Remotion](https://www.remotion.dev) becerileri: `npx remotion skills add` (kendi lisansı var)

## Lisans
MIT
