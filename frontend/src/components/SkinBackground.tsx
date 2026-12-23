export default function SkinBackground() {
  return (
    <div className="fixed inset-0 overflow-hidden bg-[#05070d]" style={{ zIndex: -1 }} aria-hidden="true">
      <video
        className="h-full w-full object-cover"
        src="/media/whale-fantasy-loop.mp4"
        autoPlay
        loop
        muted
        playsInline
      />
      <div
        className="absolute inset-0"
        style={{
          background:
            'radial-gradient(ellipse at 50% 12%, rgba(57,255,209,0.10), transparent 55%),' +
            'linear-gradient(180deg, rgba(5,7,13,0.30) 0%, rgba(5,7,13,0.46) 45%, rgba(5,7,13,0.82) 100%)',
        }}
      />
    </div>
  )
}
