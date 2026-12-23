import { useEffect, useRef, useState } from 'react'

export default function BootScreen({ onFinish }: { onFinish: () => void }) {
  const [leaving, setLeaving] = useState(false)
  const doneRef = useRef(false)
  const videoRef = useRef<HTMLVideoElement | null>(null)

  useEffect(() => {
    videoRef.current?.play().catch(() => { /* 自动播放被拦时仍按定时器结束 */ })
    const t1 = window.setTimeout(() => setLeaving(true), 2400)
    const t2 = window.setTimeout(() => finish(), 3100)
    return () => {
      window.clearTimeout(t1)
      window.clearTimeout(t2)
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  function finish() {
    if (doneRef.current) return
    doneRef.current = true
    onFinish()
  }

  function skip() {
    setLeaving(true)
    window.setTimeout(finish, 380)
  }

  return (
    <div
      onClick={skip}
      className={`fixed inset-0 z-50 flex cursor-pointer flex-col items-center justify-center overflow-hidden bg-[#05070d] transition-opacity duration-500 ${
        leaving ? 'opacity-0' : 'opacity-100'
      }`}
    >
      <video
        ref={videoRef}
        className="absolute inset-0 h-full w-full object-cover opacity-70"
        src="/media/whale-fantasy-loop.mp4"
        muted
        playsInline
        preload="auto"
      />
      <div
        className="absolute inset-0"
        style={{
          background:
            'radial-gradient(ellipse at 50% 40%, rgba(57,255,209,0.14), transparent 55%),' +
            'linear-gradient(180deg, rgba(5,7,13,0.45) 0%, rgba(5,7,13,0.72) 100%)',
        }}
      />
      <div className="relative z-10 flex flex-col items-center">
        <div className="mb-4 flex h-14 w-14 items-center justify-center rounded-2xl border border-[#39ffd1]/40 bg-[#0a1020]/70 text-xl font-semibold text-[#e8f1ff]">
          D
        </div>
        <h1 className="text-xl font-medium tracking-widest text-[#e8f1ff]">鲸鱼娘 · 未至之境</h1>
        <p className="mt-1 text-xs tracking-wider text-[#8fa8cc]">DeepSeek 聊天页面</p>
        <div className="mt-6 h-[3px] w-56 overflow-hidden rounded-full bg-[#1e3a6b]/70">
          <div className="boot-progress h-full w-full origin-left rounded-full bg-[#39ffd1]" />
        </div>
      </div>
      <div className="absolute bottom-6 right-6 rounded-full border border-[#1e3a6b] bg-[#0a1020]/70 px-3 py-1 text-xs text-[#8fa8cc]">
        点击画面跳过
      </div>
      <style>{`
        .boot-progress { animation: boot-progress 2.8s linear forwards; }
        @keyframes boot-progress { from { transform: scaleX(0); } to { transform: scaleX(1); } }
      `}</style>
    </div>
  )
}
