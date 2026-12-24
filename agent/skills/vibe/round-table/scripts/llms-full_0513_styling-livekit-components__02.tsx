// 🅰️ Set the scope of the theme directly on the `LiveKitRoom` component
<LiveKitRoom data-lk-theme="default" >
  {/* Use the color defined in LiveKit default theme. */}
  <button style={{ background: 'var(--lk-danger)' }} >My Button</button>
</LiveKitRoom>

// 🅱️ or on any regular HTML element.
<div data-lk-theme="default" >
  <LiveKitRoom >
  </LiveKitRoom>
</div>


