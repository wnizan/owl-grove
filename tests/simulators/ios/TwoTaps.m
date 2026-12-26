#import <XCTest/XCTest.h>
#import "TwoTaps.h"

// XCTest's own parts, as WebDriverAgent uses them: each touch is an event of its own, sent without waiting for the app to rest
@interface NSObject (XCTestInside)
- (id)initForTouchAtPoint:(CGPoint)point offset:(double)offset;
- (void)liftUpAtOffset:(double)offset;
- (id)initWithName:(NSString *)name interfaceOrientation:(long long)orientation;
- (void)addPointerEventPath:(id)path;
- (id)eventSynthesizer;
- (void)synthesizeEvent:(id)record completion:(void (^)(BOOL, NSError *))completion;
@end

@implementation TwoTaps
+ (void)at:(CGPoint)q gap:(double)gap dx:(double)dx {
  __block int done = 0; __block CGPoint p = q;
  void (^touch)(void) = ^{
    id path = [[NSClassFromString(@"XCPointerEventPath") alloc] initForTouchAtPoint:p offset:0];
    [path liftUpAtOffset:0.05];
    id record = [[NSClassFromString(@"XCSynthesizedEventRecord") alloc] initWithName:@"touch" interfaceOrientation:1];
    [record addPointerEventPath:path];
    [[(id)XCUIDevice.sharedDevice eventSynthesizer] synthesizeEvent:record completion:^(BOOL ok, NSError *e) { if (e) NSLog(@"touch: %@", e); done++; }];
  };
  touch();
  [NSRunLoop.currentRunLoop runUntilDate:[NSDate dateWithTimeIntervalSinceNow:0.05 + gap]];
  p.x += dx;
  touch();
  for (int i = 0; i < 200 && done < 2; i++) [NSRunLoop.currentRunLoop runUntilDate:[NSDate dateWithTimeIntervalSinceNow:0.05]];
}
@end
