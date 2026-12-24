import { Auth, EnhancerModel, audioEnhancement } from '@livekit/plugins-ai-coustics';

audioEnhancement({
  model: EnhancerModel.QuailVfS,
  auth: Auth.aiCousticsApi(process.env.AI_COUSTICS_API_KEY!),
});

