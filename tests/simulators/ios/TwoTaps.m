#import <XCTest/XCTest.h>
#import "TwoTaps.h"

@interface NSObject (XCTestInside)
- (id)initForTouchAtPoint:(CGPoint)point offset:(double)offset;
- (void)pressDownAtOffset:(double)offset;
- (void)liftUpAtOffset:(double)offset;
- (id)initWithName:(NSString *)name interfaceOrientation:(long long)orientation;
- (void)addPointerEventPath:(id)path;
- (id)eventSynthesizer;
- (void)synthesizeEvent:(id)record completion:(void (^)(BOOL, NSError *))completion;
@end

@implementation TwoTaps
+ (void)at:(CGPoint)p gap:(double)gap {
  id record = [[NSClassFromString(@"XCSynthesizedEventRecord") alloc] initWithName:@"two taps" interfaceOrientation:1];
  for (int i = 0; i < 2; i++) {
    double t = i * (0.05 + gap);
    id path = [[NSClassFromString(@"XCPointerEventPath") alloc] initForTouchAtPoint:p offset:t];
    [path liftUpAtOffset:t + 0.05];
    [record addPointerEventPath:path];
  }
  __block BOOL done = NO;
  [[(id)XCUIDevice.sharedDevice eventSynthesizer] synthesizeEvent:record completion:^(BOOL ok, NSError *e) { if (e) NSLog(@"two taps: %@", e); done = YES; }];
  for (int i = 0; i < 200 && !done; i++) [NSRunLoop.currentRunLoop runUntilDate:[NSDate dateWithTimeIntervalSinceNow:0.05]];
}
@end
