#import <Metal/Metal.h>
#import <MetalPerformanceShaders/MetalPerformanceShaders.h>

int main(void) {
    @autoreleasepool {
        id<MTLDevice> device = MTLCreateSystemDefaultDevice();
        if (!device) {
            puts("No Metal device accessible");
            return 1;
        }
        printf("GPU %s MPS supported %d\n", device.name.UTF8String,
               MPSSupportsMTLDevice(device));
        id<MTLCommandQueue> queue = [device newCommandQueue];
        id<MTLCommandBuffer> buffer = [queue commandBuffer];
        if (!buffer) return 2;
        id<MTLBuffer> result = [device newBufferWithLength:256 options:MTLResourceStorageModeShared];
        if (!result) return 3;
        id<MTLBlitCommandEncoder> encoder = [buffer blitCommandEncoder];
        [encoder fillBuffer:result range:NSMakeRange(0,256) value:42];
        [encoder endEncoding];
        [buffer commit];
        [buffer waitUntilCompleted];
        for (int i=0; i<256; i++) if (((unsigned char *)result.contents)[i]!=42) return 4;
        puts("Metal fill verified");
        return buffer.status != MTLCommandBufferStatusCompleted;
    }
}
