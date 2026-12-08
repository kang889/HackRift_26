export default function Home() {
  return (
    <>
      <nav className="flex h-16 items-center border-b border-slate-200 bg-white px-6 sm:px-10">
        <div
          aria-label="Template logo"
          className="flex size-10 items-center justify-center rounded-xl border border-dashed border-emerald-900/30 text-xs font-semibold text-emerald-900"
        >
          Logo
        </div>
      </nav>
      <main className="mx-auto flex min-h-[calc(100vh-4rem)] max-w-3xl items-center justify-center px-6 py-16 text-center">
        <section className="w-full">
          <p className="text-sm font-semibold text-white">
            Multilingual Paramedic Voice Interviewer
          </p>
          <h1 className="mt-3 text-4xl font-bold text-white sm:text-5xl">
            Patient Interview
          </h1>
          <p className="mx-auto mt-5 max-w-xl text-lg leading-8 text-white/85">
            Lorem Ipsum Starting Page
          </p>
        </section>
      </main>
    </>
  );
}
