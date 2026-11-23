import React from "react";
import { Composition } from "remotion";
import { Main, DURATION, FPS, WIDTH, HEIGHT } from "./Main";

export const RemotionRoot: React.FC = () => (
  <Composition id="Main" component={Main} durationInFrames={DURATION} fps={FPS} width={WIDTH} height={HEIGHT} />
);
