import { animate, onScroll } from 'animejs';

export function animateProgress(render, scrollTarget = null) {
  if (matchMedia('(prefers-reduced-motion: reduce)').matches) {
    render(1);
    return;
  }

  const frame = { progress: 0 };
  const scroll = scrollTarget && onScroll({
    target: scrollTarget,
    enter: '90% top',
    leave: '44% 60%',
    sync: true,
    onUpdate: observer => render(observer.progress),
  });
  const animation = animate(frame, {
    progress: 1,
    duration: 1250,
    ease: scroll ? 'linear' : 'outCubic',
    autoplay: scroll || true,
    onUpdate: scroll ? undefined : () => render(frame.progress),
  });

  return () => {
    animation.cancel();
    scroll?.revert();
  };
}
