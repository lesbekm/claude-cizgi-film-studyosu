import React from 'react';
import {AbsoluteFill, Composition, interpolate, registerRoot, spring, useCurrentFrame, useVideoConfig, random} from 'remotion';

type Card = {title: string; subtitle: string; top: string; bottom: string; accent: string; seconds: number};
/** Титры: буквы прыгают по одной. Турецкие буквы проверены (İ ı ğ ş ç ö ü). */
const TitleCard: React.FC<Card> = ({title, subtitle, top, bottom, accent, seconds}) => {
  const f = useCurrentFrame(); const {fps, width, height} = useVideoConfig(); const end = seconds * fps;
  const out = interpolate(f, [end - 8, end - 1], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  let k = 0;
  return (
    <AbsoluteFill style={{background: `linear-gradient(${top}, ${bottom})`}}>
      {Array.from({length: 70}, (_, i) => { const s = 3 + random('s' + i) * 7; return <div key={i} style={{position: 'absolute', left: random('x' + i) * width, top: random('y' + i) * height, width: s, height: s, borderRadius: s, background: '#fff', opacity: 0.25 + 0.6 * Math.abs(Math.sin(f / 14 + i))}} />; })}
      <AbsoluteFill style={{justifyContent: 'center', alignItems: 'center', opacity: out, fontFamily: '"Baloo 2","Comic Sans MS","Segoe UI",sans-serif'}}>
        <div style={{display: 'flex', flexWrap: 'wrap', justifyContent: 'center', gap: '0 44px', maxWidth: width * 0.86}}>
          {title.split(' ').map((w, wi) => <span key={wi} style={{display: 'inline-flex'}}>{Array.from(w).map((c, i) => { const p = spring({frame: f - k++ * 1.5, fps, config: {damping: 9, stiffness: 150}}); return <span key={i} style={{fontSize: 168, fontWeight: 800, lineHeight: 1.15, color: accent, transform: `translateY(${(1 - p) * 160}px) scale(${p})`, textShadow: '0 9px 0 rgba(10,8,50,.55)'}}>{c}</span>; })}</span>)}
        </div>
        <div style={{fontSize: 50, color: '#fff', marginTop: 26, opacity: interpolate(f, [18, 28], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'})}}>{subtitle}</div>
      </AbsoluteFill>
    </AbsoluteFill>);
};
type Word = {w: string; t0: number; t1: number};
/** Караоке для песен: строка слов, поющееся слово подпрыгивает. Рендерить с прозрачностью (ProRes 4444) и накладывать в FFmpeg. */
const Lyrics: React.FC<{lines: Word[][]; accent: string; seconds: number}> = ({lines, accent}) => {
  const f = useCurrentFrame(); const {fps} = useVideoConfig(); const t = f / fps;
  const line = lines.find((l) => t >= l[0].t0 - 0.3 && t <= l[l.length - 1].t1 + 0.3); if (!line) return null;
  return <AbsoluteFill style={{justifyContent: 'flex-end', alignItems: 'center', paddingBottom: 70}}><div style={{display: 'flex', gap: 26, fontFamily: '"Comic Sans MS","Segoe UI",sans-serif', fontWeight: 800, fontSize: 84}}>{line.map((x, i) => { const on = t >= x.t0 && t <= x.t1; return <span key={i} style={{color: on ? accent : '#fff', transform: `translateY(${on ? -14 : 0}px) scale(${on ? 1.12 : 1})`, textShadow: '0 5px 0 #1b1550, 0 0 14px #1b1550'}}>{x.w}</span>; })}</div></AbsoluteFill>;
};
const dur = ({props}: {props: {seconds: number}}) => ({durationInFrames: Math.round(props.seconds * 24)});
registerRoot(() => <>
  <Composition id="TitleCard" component={TitleCard} width={1920} height={1080} fps={24} durationInFrames={72} calculateMetadata={dur as never} defaultProps={{title: 'Başlık', subtitle: 'Copadam AI', top: '#1a1650', bottom: '#4b3f9e', accent: '#ffd86b', seconds: 3}} />
  <Composition id="Lyrics" component={Lyrics} width={1920} height={1080} fps={24} durationInFrames={72} calculateMetadata={dur as never} defaultProps={{lines: [[{w: 'Merhaba', t0: 0.4, t1: 1}, {w: 'çocuklar', t0: 1, t1: 2}]], accent: '#ffd86b', seconds: 3}} />
</>);
