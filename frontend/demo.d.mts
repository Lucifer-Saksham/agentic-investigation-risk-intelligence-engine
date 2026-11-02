import type { RecordedDemoFixture, AirieDataProvider } from './types'
export declare function createDemo(input: unknown): {
  fixture: RecordedDemoFixture
  request: AirieDataProvider['request']
}
