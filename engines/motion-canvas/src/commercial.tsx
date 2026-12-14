import {makeScene2D, Rect, Txt, Circle} from '@motion-canvas/2d';
import {all, createRef, waitFor, easeInOutCubic} from '@motion-canvas/core';
import job from './job.json';
export default makeScene2D(function* (view) {
  const orb = createRef<Circle>();
  const headline = createRef<Txt>();
  const card = createRef<Rect>();
  const label = createRef<Txt>();
  view.add(<>
    <Rect size={['100%','100%']} fill="#10141b"/>
    <Circle ref={orb} size={700} fill={job.accent} opacity={0.15} scale={0.5} y={-400}/>
    <Txt ref={headline} text={job.hook} fill="#ffffff" fontSize={84} fontWeight={800} width={900} textWrap textAlign="center" y={-420} opacity={0}/>
    <Rect ref={card} width={860} height={340} radius={52} fill="#24313b" stroke={job.accent} lineWidth={3} scale={0.65} opacity={0}>
      <Txt ref={label} text="" opacity={0} fill="#ffffff" fontSize={68} fontWeight={700} width={780} textWrap textAlign="center"/>
    </Rect>
    <Txt text={job.brand} fill={job.accent} fontSize={40} y={760}/>
  </>);
  yield* all(headline().opacity(1,0.7),headline().y(-300,0.7,easeInOutCubic),orb().scale(1,1.2));
  yield* waitFor(1.3);
  yield* all(card().opacity(1,0.5),card().scale(1,0.5));
  for (const feature of job.features) {
    label().text(feature);
    yield* all(label().opacity(1,0.35),card().rotation(0,0.35));
    yield* waitFor(1.3);
    yield* all(label().opacity(0,0.35),card().rotation(-3,0.35));
  }
  yield* all(card().opacity(0,0.6),headline().opacity(0,0.6),orb().scale(1.6,0.6));
  headline().text(job.cta);
  headline().y(0);
  yield* headline().opacity(1,0.7);
  yield* waitFor(2);
});
