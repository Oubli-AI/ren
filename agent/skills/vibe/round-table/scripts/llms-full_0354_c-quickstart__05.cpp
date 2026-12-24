#include <atomic>
#include <chrono>
#include <cmath>
#include <csignal>
#include <cstdint>
#include <cstdlib>
#include <exception>
#include <iostream>
#include <memory>
#include <thread>
#include <vector>

#include "livekit/livekit.h"

namespace {

std::atomic<bool> g_running{true};

void handleSignal(int) { g_running.store(false); }

void generateAudio(const std::shared_ptr<livekit::AudioSource>& audio_source) {
  constexpr int kSampleRate = 48000;
  constexpr int kChannels = 1;
  constexpr int kSamplesPer10Ms = kSampleRate / 100;
  constexpr double kFrequencyHz = 440.0;
  constexpr double kPi = 3.14159265358979323846;

  std::uint64_t sample_index = 0;

  while (g_running.load()) {
    std::vector<std::int16_t> samples(kSamplesPer10Ms * kChannels);
    for (int i = 0; i < kSamplesPer10Ms; ++i) {
      const double t = static_cast<double>(sample_index++) / kSampleRate;
      const double value = std::sin(2.0 * kPi * kFrequencyHz * t);
      samples[i] = static_cast<std::int16_t>(value * 16000.0);
    }

    livekit::AudioFrame frame(std::move(samples), kSampleRate, kChannels, kSamplesPer10Ms);
    audio_source->captureFrame(frame);
    std::this_thread::sleep_for(std::chrono::milliseconds(10));
  }
}

void generateVideo(const std::shared_ptr<livekit::VideoSource>& video_source) {
  constexpr int kWidth = 1280;
  constexpr int kHeight = 720;
  constexpr int kFps = 30;

  int frame_count = 0;

  while (g_running.load()) {
    auto frame = livekit::VideoFrame::create(kWidth, kHeight, livekit::VideoBufferType::RGBA);
    std::uint8_t* pixels = frame.data();
    const auto hue = static_cast<std::uint8_t>((frame_count * 2) % 256);

    for (int y = 0; y < kHeight; ++y) {
      for (int x = 0; x < kWidth; ++x) {
        const int offset = (y * kWidth + x) * 4;
        pixels[offset] = static_cast<std::uint8_t>((x * 255) / kWidth);
        pixels[offset + 1] = static_cast<std::uint8_t>((y * 255) / kHeight);
        pixels[offset + 2] = hue;
        pixels[offset + 3] = 255;
      }
    }

    video_source->captureFrame(frame);
    ++frame_count;
    std::this_thread::sleep_for(std::chrono::milliseconds(1000 / kFps));
  }
}

} // namespace

int main() {
  const char* url = std::getenv("LIVEKIT_URL");
  const char* token = std::getenv("LIVEKIT_TOKEN");
  if (url == nullptr || token == nullptr) {
    std::cerr << "Set LIVEKIT_URL and LIVEKIT_TOKEN environment variables\n";
    return 1;
  }

  std::signal(SIGINT, handleSignal);

  livekit::initialize(livekit::LogLevel::Info);

  auto room = std::make_unique<livekit::Room>();
  livekit::RoomOptions room_options;
  room_options.auto_subscribe = true;

  if (!room->connect(url, token, room_options)) {
    std::cerr << "Failed to connect\n";
    livekit::shutdown();
    return 1;
  }

  std::cout << "Connected to room\n";

  auto audio_source = std::make_shared<livekit::AudioSource>(48000, 1);
  auto audio_track = livekit::LocalAudioTrack::createLocalAudioTrack("audio", audio_source);

  livekit::TrackPublishOptions audio_options;
  audio_options.source = livekit::TrackSource::SOURCE_MICROPHONE;

  try {
    if (auto lp = room->localParticipant().lock()) {
      lp->publishTrack(audio_track, audio_options);
    }
    else
    {
      std::cerr << "Failed to get local participant\n";
      return 1;
    }
    std::cout << "Published audio track\n";
  } catch (const std::exception& error) {
    std::cerr << "Failed to publish audio: " << error.what() << "\n";
    return 1;
  }

  auto video_source = std::make_shared<livekit::VideoSource>(1280, 720);
  auto video_track = livekit::LocalVideoTrack::createLocalVideoTrack("video", video_source);

  livekit::TrackPublishOptions video_options;
  video_options.source = livekit::TrackSource::SOURCE_CAMERA;

  try {
    if (auto lp = room->localParticipant().lock()) {
      lp->publishTrack(video_track, video_options);
    }
    else
    {
      std::cerr << "Failed to get local participant\n";
      return 1;
    }
    std::cout << "Published video track\n";
  } catch (const std::exception& error) {
    std::cerr << "Failed to publish video: " << error.what() << "\n";
    return 1;
  }

  std::thread audio_thread(generateAudio, audio_source);
  std::thread video_thread(generateVideo, video_source);

  std::cout << "Streaming synthetic audio and video. Press Ctrl+C to stop.\n";
  while (g_running.load()) {
    std::this_thread::sleep_for(std::chrono::milliseconds(100));
  }

  if (audio_thread.joinable()) {
    audio_thread.join();
  }
  if (video_thread.joinable()) {
    video_thread.join();
  }

  room.reset();
  livekit::shutdown();
  return 0;
}

