import * as aiCoustics from '@livekit/plugins-ai-coustics';

aiCoustics.audioEnhancement({
  model: aiCoustics.EnhancerModel.QuailL,
  modelParameters: {
    enhancementLevel: 0.8,
  },
})

